"""Cheveux, barbes, sourcils et fourrures : des mèches guides peignées sur la peau.

Une mèche guide = une ligne, sa grosseur, et la normale de la peau sous elle. Elle devient un
ruban en pointe (ribbons), peint avec une tuile de brins (lock_tile), posé sur un dessous lisse
(under) dont les brins peints (paint) suivent les mêmes guides : on ne voit jamais la peau entre
les mèches, et rien ne ressemble à des éclats."""
import math

import bpy
import numpy as np
from scipy.spatial import cKDTree

import forme
import maille
import kit
import opus_lib as L
import opus_peinture as T

F = np.float32
DOWN = np.array([0.0, -1.0, 0.0])


class Locks:
    """Un ensemble de mèches guides."""

    def __init__(self):
        self.lines, self.radii, self.normals, self.flat = [], [], [], []

    def add(self, points, radii, normals, flat=0.55):
        P = np.asarray(points, float)
        n = len(P)
        self.lines.append(P)
        self.radii.append(L.spread(radii, n))
        N = np.broadcast_to(np.asarray(normals, float), (n, 3)).copy()
        self.normals.append(L.unit(N))
        self.flat.append(flat)

    def __len__(self):
        return len(self.lines)

    def extend(self, other):
        for k in ('lines', 'radii', 'normals', 'flat'):
            getattr(self, k).extend(getattr(other, k))

    def mirrored(self):
        out = Locks()
        m = np.array([-1.0, 1, 1])
        for p, r, n, f in zip(self.lines, self.radii, self.normals, self.flat):
            out.add(p * m, r, n * m, f)
        return out

    def fuse(self, field, k=0.0016, base=None):
        """Fond toutes les mèches dans le volume."""
        for P, R, N, f in zip(self.lines, self.radii, self.normals, self.flat):
            field.path(P, R, k, len(P), flat=(N[len(P) // 3], f))
        return field

    def ribbons(self, name, mat, rows=6, wide=1.15, bow=0.42, round_=0.40, variants=5, seed=1, lift=0.0014, soft=0.68):
        """Rubans : un par mèche, bombés en travers (bow). soft : part de la lumière prise par la
        masse entière plutôt que par chaque mèche, pour que les cheveux ne brillent pas comme du
        papier froissé. Tuile : S du pied (0) à la pointe (1), V en travers."""
        rnd = np.random.default_rng(seed)
        mids = np.array([p[len(p) // 2] for p in self.lines])
        mean = np.array([L.unit(q.mean(0)) for q in self.normals])
        d, i = cKDTree(mids).query(mids, k=min(24, len(mids)))
        d, i = d.reshape(len(mids), -1), i.reshape(len(mids), -1)
        mass = L.unit((mean[i] * np.exp(-(d / 0.022) ** 2)[..., None]).sum(1))
        verts, faces, uvs, nors = [], [], [], []
        base = 0
        ci, si = math.cos(round_), math.sin(round_)
        for line, rad, nor, whole in zip(self.lines, self.radii, self.normals, mass):
            s = L.arc_length(line)
            if s[-1] < 1e-5:
                continue
            t = np.linspace(0, s[-1], rows)
            P = np.stack([np.interp(t, s, line[:, k]) for k in range(3)], 1)
            N = L.unit(np.stack([np.interp(t, s, nor[:, k]) for k in range(3)], 1))
            W = np.interp(t, s, rad)[:, None] * wide
            way = L.unit(np.gradient(P, axis=0))
            B = L.unit(np.cross(way, N))
            N = np.cross(B, way)
            P = P + N * rnd.uniform(0, lift)
            grid = np.stack([P - B * W - N * W * bow, P + N * W * 0.10, P + B * W - N * W * bow], 1)
            lit = L.unit(N * (1 - soft) + whole * soft)
            nn = np.stack([L.unit(lit * ci - B * si), lit, L.unit(lit * ci + B * si)], 1)
            k = int(rnd.integers(0, variants))
            v = np.array([0.0, 0.5, 1.0]) if rnd.random() < 0.5 else np.array([1.0, 0.5, 0.0])
            u = np.linspace(0, 1, rows)
            for i in range(rows - 1):
                for j in range(2):
                    q = (i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j)
                    faces.append(tuple(base + a for a in q))
                    uvs += [(u[a // 3] + T.VARIANT * k, v[a % 3]) for a in q]
                    nors += [nn[a // 3, a % 3] for a in q]
            verts.append(grid.reshape(-1, 3))
            base += rows * 3
        v = np.concatenate(verts).astype(F)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(v))
        me.vertices.foreach_set('co', np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).ravel())
        f = np.array(faces, np.int32)
        me.loops.add(f.size)
        me.loops.foreach_set('vertex_index', f.ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set('loop_start', np.arange(0, f.size, 4, dtype=np.int32))
        me.uv_layers.new(name='param').uv.foreach_set('vector', np.array(uvs, F).ravel())
        me.attributes.new('wn', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', np.array(nors, F).ravel())
        me.update(calc_edges=True)
        me.materials.append(kit.material(mat))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def only(self, test):
        """Garde les mèches dont la ligne passe le test."""
        keep = [i for i, p in enumerate(self.lines) if test(p)]
        for k in ('lines', 'radii', 'normals', 'flat'):
            setattr(self, k, [getattr(self, k)[i] for i in keep])
        return self

    def combed(self, least=0.52, near=15):
        """Retire les mèches qui partent à contresens ou en travers de leurs voisines."""
        if len(self.lines) < 12:
            return self
        way = np.array([L.unit(p[-1] - p[0]) for p in self.lines])
        root = np.array([p[0] for p in self.lines])
        _, i = cKDTree(root).query(root, k=min(near, len(root)))
        good = (way * L.unit(way[i[:, 1:]].sum(1))).sum(1) > least
        for k in ('lines', 'radii', 'normals', 'flat'):
            setattr(self, k, [v for v, g in zip(getattr(self, k), good) if g])
        return self

    def _cut(self, ends, taper=(1, 0.8, 0.14)):
        """Raccourcit chaque mèche à ends[i] points, en l'effilant ; moins de quatre : elle disparaît."""
        out = Locks()
        for p, r, m, f, b in zip(self.lines, self.radii, self.normals, self.flat, ends):
            if b >= len(p):
                out.add(p, r, m, f)
            elif b >= 4:
                out.add(p[:b], r[:b] * np.interp(np.arange(b), [0, b - 2, b - 1], taper), m[:b], f)
        self.lines, self.radii, self.normals, self.flat = out.lines, out.radii, out.normals, out.flat
        return self

    def unbent(self, bend=62.0):
        """Coupe une mèche là où elle fait un coude trop sec."""
        ends, most = [], math.cos(math.radians(bend))
        for p in self.lines:
            d = L.unit(np.diff(p, axis=0))
            k = np.nonzero((d[1:] * d[:-1]).sum(1) < most)[0]
            ends.append(int(k[0]) + 2 if len(k) else len(p))
        return self._cut(ends)

    def near(self, fields, far=0.009):
        """Coupe une mèche là où elle s'éloigne de plus de far de tous ces volumes : aucune ne flotte."""
        if not self.lines:
            return self
        n = [len(p) for p in self.lines]
        q = np.concatenate(self.lines).astype(F)
        v = np.split(np.min([f.value(q) for f in fields], 0), np.cumsum(n)[:-1])
        ends = []
        for d in v:
            k = np.nonzero(d > far)[0]
            ends.append(int(k[0]) if len(k) else len(d))
        return self._cut(ends)

    def above(self, field, deep=0.0008):
        """Arrête chaque mèche là où elle entre dans ce volume (la peau) : aucun bout n'en ressort plus
        loin. Une mèche presque toute enfouie disparaît."""
        if not self.lines:
            return self
        n = [len(p) for p in self.lines]
        v = np.split(field.value(np.concatenate(self.lines).astype(F)), np.cumsum(n)[:-1])
        out = Locks()
        for p, r, m, f, d in zip(self.lines, self.radii, self.normals, self.flat, v):
            up = np.nonzero(d >= -deep)[0]
            if len(up) == 0:
                continue
            low = np.nonzero(d[up[0]:] < -deep)[0]
            a, b = up[0], up[0] + low[0] + 1 if len(low) else len(p)
            if b - a >= 4:
                r = r[a:b] * (np.interp(np.arange(b - a), [0, b - a - 2, b - a - 1], [1, 0.8, 0.12]) if len(low) else 1.0)
                out.add(p[a:b], r, m[a:b], f)
        self.lines, self.radii, self.normals, self.flat = out.lines, out.radii, out.normals, out.flat
        return self

    def tree(self):
        """Points échantillonnés le long des mèches, pour la peinture."""
        P, T, N, S, W, I = [], [], [], [], [], []
        rnd = np.random.default_rng(7)
        for k, (line, rad, nor) in enumerate(zip(self.lines, self.radii, self.normals)):
            s = L.arc_length(line)
            n = max(int(s[-1] / 0.0035), 3)
            t = np.linspace(0, s[-1], n)
            q = np.stack([np.interp(t, s, line[:, a]) for a in range(3)], 1)
            m = np.stack([np.interp(t, s, nor[:, a]) for a in range(3)], 1)
            P.append(q)
            T.append(L.unit(np.gradient(q, axis=0)))
            N.append(L.unit(m))
            S.append(np.stack([t, t / max(s[-1], 1e-6)], 1))
            W.append(np.interp(t, s, rad))
            I.append(np.full(n, k))
        self.P, self.T, self.N = np.concatenate(P), np.concatenate(T), np.concatenate(N)
        self.S, self.W, self.I = np.concatenate(S), np.concatenate(W), np.concatenate(I)
        self.tint = rnd.random(len(self.lines)).astype(F)
        self.kd = cKDTree(self.P)
        return self

    def paint(self, t, root, mid, tip, grey=None, seed=0, fine=1.0, shine=0.30, contrast=1.0, dark=0.52):
        """Recette : brins dans le sens des mèches. root, mid, tip : couleurs du pied à la pointe ;
        grey : (couleur, part) de mèches blanchies."""
        if not hasattr(self, 'kd'):
            self.tree()
        d, i = self.kd.query(t.P, workers=4)
        T, N = self.T[i].astype(F), self.N[i].astype(F)
        q = t.P - self.P[i].astype(F)
        B = np.cross(T, N)
        across, along = (q * B).sum(1), self.S[i, 0].astype(F) + (q * T).sum(1)
        lift = (q * N).sum(1)
        u = np.arctan2(across, lift + self.W[i].astype(F) * 0.6) * self.W[i].astype(F) + across * 0.4
        f = self.S[i, 1].astype(F)
        lock = self.I[i]
        wave = 0.0010 * L.gnoise(np.stack([along * 55, lock * 3.7, 0 * u], 1).astype(F), seed + 9)

        def streak(freq, stretch, k):
            return L.pmap(lambda p: L.gnoise(p, seed + k), np.stack([(u + wave) * freq * fine, along * stretch, lock * 1.37], 1).astype(F))
        a = streak(460, 9, 1)
        b = streak(1000, 16, 2) * t.fine(0.0014)
        c = streak(190, 5, 3)
        tint = self.tint[lock]
        lum = 0.50 + 0.34 * (tint - 0.5) + contrast * (0.22 * a + 0.16 * b + 0.18 * c)
        col = L.mix(root, mid, np.clip(L.step(0.0, 0.35, f) * 0.75 + (lum - 0.5) * 0.9 + 0.10, 0, 1))
        col = L.mix(col, tip, np.clip(L.step(0.35, 1.0, f) * 0.55 + (lum - 0.5) * 1.1, 0, 1) * 0.85)
        if grey is not None:
            g = L.step(1 - grey[1] - 0.12, 1 - grey[1] + 0.12, tint * 0.75 + 0.25 * (0.5 + 0.5 * a) + 0.12 * c)
            col = L.mix(col, np.asarray(grey[0], F) * (0.62 + 0.34 * lum)[:, None], g * 0.50)
        col = col * (0.80 + 0.42 * lum)[:, None]
        # reflet doux sur le dessus des mèches, fond des sillons sombre
        gloss = np.exp(-(((t.U - 0.42 + 0.10 * c) / 0.26) ** 2)) * L.step(-0.2, 0.7, lum - 0.3)
        col = L.mix(col, np.minimum(np.asarray(tip, F) * 1.35 + 22, 255), gloss * shine)
        groove = L.step(-20, -420, t.C1)
        col = col * (1 - dark * groove)[:, None]
        return col, 0.00045 * a + 0.00030 * b + 0.0004 * c - 0.0009 * groove


def lock_tile(root, mid, tip, seed=0, strands=26, grey=None, wave=0.022, contrast=0.36, edge=0.42, gloss=0.14, lone=0.5):
    """Tuile d'une mèche : brins fins, pied sombre, reflet doux au milieu, bords dans l'ombre (la
    mèche paraît ronde). grey : (couleur, part) de brins blanchis ; lone : à quel point cette mèche-ci
    est blanche (0 à 1)."""
    root, mid, tip = (np.asarray(k, F) for k in (root, mid, tip))

    def paint(u, v):
        x = u - 0.5
        bend = u + wave * np.sin(v * 5.0 + seed * 1.3) * (0.3 + v) + 0.03 * L.gnoise(np.stack([u * 3, v * 2.2, 0 * u + seed], 1).astype(F), seed + 5)
        gather = 0.5 + (bend - 0.5) * (1 + 0.9 * v)                 # les brins se rejoignent à la pointe

        def streak(count, along, k):
            return L.gnoise(np.stack([gather * count, v * along, 0 * u + k * 7.3 + seed], 1).astype(F), seed + k)
        a, b, c = streak(strands * 0.42, 1.0, 0), streak(strands, 1.5, 1), streak(strands * 2.3, 2.6, 2)
        lum = 0.5 + contrast * (0.42 * a + 0.55 * b + 0.42 * c)
        col = L.mix(root, mid, np.clip(L.step(0.0, 0.38, v + 0.15 * a) * 0.9 + (lum - 0.5) * 0.6, 0, 1))
        col = L.mix(col, tip, np.clip(L.step(0.30, 1.0, v + 0.20 * b) * 0.65 + (lum - 0.5) * 0.9, 0, 1) * 0.9)
        if grey is not None:
            g = L.step(0.20, 0.95, grey[1] * 0.55 + 0.75 * (lone - 0.5) + 0.25 + 0.45 * b + 0.35 * a)
            col = L.mix(col, np.asarray(grey[0], F) * (0.80 + 0.35 * v)[:, None], g * 0.85)
        col = col * np.clip(0.55 + 0.90 * lum, 0.35, 1.35)[:, None]
        shine = np.exp(-(((v - 0.36 - 0.06 * a) / 0.15) ** 2)) * np.exp(-((x / 0.30) ** 2)) * np.clip(0.5 + 1.2 * b, 0, 1.4)
        col = L.mix(col, np.minimum(tip * 1.30 + 26, 255), shine * gloss)
        col = col * (1 - edge * L.step(0.26, 0.50, np.abs(x) - 0.03 * b))[:, None]
        return np.minimum(col, 255) * (0.62 + 0.38 * L.step(0.0, 0.22, v))[:, None]
    return paint


def lock_swatch(root, mid, tip, seed=0, long=0.075, wide=0.017, variants=5, res=2.2, **more):
    """L'échantillon partagé par toutes les mèches d'une couleur."""
    tiles = [lock_tile(root, mid, tip, seed + 11 * k, lone=((k * 0.38 + 0.2) % 1.0), **more) for k in range(variants)]

    class Mix(T.Swatch):
        def recipe(self, t):
            c, h = np.zeros((len(t), 3), F), np.zeros(len(t), F)
            for k in np.unique(t.K):
                m = np.nonzero(t.K == k)[0]
                c[m] = tiles[int(k) % len(tiles)](t.V[m], t.S[m])
            return c * F(self.shade), h
    return Mix(None, long, wide, res, unit=True, variants=variants, shade=0.95)


def under(field, mask, thick, step=None, sink=0.004, lo=None, hi=None, extra=None):
    """Le dessous lisse d'une chevelure : la peau gonflée de thick là où mask(points) vaut 1, et
    enfoncée ailleurs. extra(volume) : ajoute des masses (longue barbe, chignon)."""
    if step is None:
        g = field.copy()
    else:
        lo = [a[0] for a in field.ax] if lo is None else lo
        hi = [a[-1] for a in field.ax] if hi is None else hi
        g = L.Field(*[L.ticks(a, b, step) for a, b in zip(lo, hi)])
        x, y, z = np.meshgrid(*g.ax, indexing='ij')
        g.d = field.value(np.stack([x.ravel(), y.ravel(), z.ravel()], 1)).reshape(g.d.shape)

    def grow(P, N):
        m = np.asarray(mask(P), F)
        t = np.asarray(thick(P), F) if callable(thick) else F(thick)
        return m * t - (1 - m) * F(sink)
    g.push(grow)
    if extra:
        extra(g)
    return g


def exposed(field, name, mat, tris, hidden, weight=None, crumbs=0.04):
    """Maille d'un volume sans ses parties cachées : on les retire avant d'alléger, et tous les
    triangles servent à ce qu'on voit."""
    v, q = field.mesh()
    m = np.asarray(hidden(v), bool)
    q = q[~m[q].all(1)]
    if len(q) == 0:
        raise ValueError('rien de visible : %s' % name)
    lab = np.arange(len(v), dtype=np.int32)                      # sans les miettes
    while True:
        low = lab[q].min(1)
        new = lab.copy()
        for k in range(4):
            np.minimum.at(new, q[:, k], low)
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    names, count = np.unique(lab[q[:, 0]], return_counts=True)
    q = q[np.isin(lab[q[:, 0]], names[count > max(crumbs * len(q), 8)])]
    used = np.unique(q)
    back = np.zeros(len(v), np.int32)
    back[used] = np.arange(len(used))
    v, q = v[used], back[q]
    ob = L.raw_object(name, v, q, mat)
    ratio = tris / (2.0 * len(q))
    if ratio < 1:
        forme.only(ob)
        mod = ob.modifiers.new('m', 'DECIMATE')
        mod.ratio = ratio
        if weight is not None:
            group = ob.vertex_groups.new(name='poids')
            w = np.round(np.clip(weight(v), 0.02, 1.0), 2)
            for value in np.unique(w):
                group.add(np.nonzero(w == value)[0].tolist(), float(value), 'REPLACE')
            mod.vertex_group, mod.vertex_group_factor = 'poids', 0.003
        bpy.ops.object.modifier_apply(modifier='m')
        ob.vertex_groups.clear()
        L.unfold(ob, field)
    L.own_normals(ob, field)
    maille.flatten(ob, field)
    L.FIELDS[ob.name] = field
    return ob


def comb(field, root, way, length, steps=9, lift=(0.004, 0.010, 0.003), gravity=0.25, sway=0.0, rnd=None, curl=0.0, stiff=0.7, free=0.0, turns=1.1):
    """Peigne une mèche : part de root dans la direction way, suit le volume à la hauteur lift
    (pied, milieu, pointe), puis tombe. curl : ampleur des ondulations (m), turns : leur nombre ;
    free : la pointe quitte la peau. Rend (points, normales)."""
    rnd = rnd or np.random.default_rng(1)
    p = np.asarray(root, float).copy()
    d = L.unit(np.asarray(way, float))
    ds = length / steps
    pts, nor = [], []
    side0 = rnd.normal(0, 1, 3)
    ph = rnd.uniform(0, 6.28)
    for k in range(steps + 1):
        f = k / steps
        n = field.normal(p, 0.006)[0].astype(float)
        v = float(field.value(p)[0])
        want = np.interp(f, [0, 0.5, 1], lift)
        if v < want:
            p = p + n * min(want - v, 0.02)
        elif v < 0.05 and not (free and f > 0.5):
            p = p - n * (v - want) * 0.7
        pts.append(p.copy())
        m = n if v < 0.06 else (nor[-1] if nor else n)
        nor.append(L.unit(nor[-1] * 0.62 + m * 0.38) if nor else m)               # le ruban tourne doucement, sans se tordre
        near = max(0.0, 1 - v / 0.05)
        w = d * stiff + DOWN * gravity * (0.4 + f) + L.unit(np.cross(n, d)) * sway * math.sin(ph + f * 5)
        w = w - n * (w @ n) * near
        d = L.unit(w)
        if curl:                                   # ondule autour du trajet, sans s'en éloigner
            a = ph + f * turns * math.tau
            pts[-1] = pts[-1] + (np.cross(d, n) * math.cos(a) + n * (0.5 * math.sin(a) + 0.35)) * curl * min(f * 1.6, 1.0)
        p = p + d * ds
    return np.array(pts), np.array(nor)


def scatter(points, count, gap, seed=1):
    """Choisit des points bien répartis (au moins gap entre eux)."""
    rnd = np.random.default_rng(seed)
    pts = np.asarray(points, float)
    order = rnd.permutation(len(pts))
    keep = []
    cell = {}
    for i in order:
        p = pts[i]
        c = tuple(np.floor(p / gap).astype(int))
        ok = True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for q in cell.get((c[0] + dx, c[1] + dy, c[2] + dz), ()):
                        if ((p - q) ** 2).sum() < gap * gap:
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            keep.append(p)
            cell.setdefault(c, []).append(p)
            if len(keep) >= count:
                break
    return np.array(keep).reshape(-1, 3)


def surface(field, want, seed=1, budget=60000):
    """Sommets de la surface du volume qui vérifient want(points)."""
    v, _ = field.mesh()
    v = v[want(v)]
    if len(v) > budget:
        v = v[np.random.default_rng(seed).choice(len(v), budget, replace=False)]
    return v


def cover(field, want, way, length, gap, radius, seed=1, count=4000, lift=(0.002, 0.007, 0.002), gravity=0.25, jitter=0.18, steps=7, flat=0.5, curl=0.0, sway=0.15, stiff=0.7, profile=(0.55, 1.0, 0.92, 0.60, 0.10), free=0.0, vary=0.25, turns=1.1, stray=0.030, under=-1.1, bend=62.0):
    """Couvre une zone de mèches : want(points) dit où ; way(point, normale) la direction ;
    length(point) ou nombre ; under : pas de racine là où le volume regarde plus bas que cela ; bend :
    angle (degrés) où une mèche qui se casse est coupée. Rend des Locks."""
    rnd = np.random.default_rng(seed)
    roots = scatter(surface(field, want, seed), count, gap, seed)
    out = Locks()
    if len(roots) == 0:
        return out
    nor = field.normal(roots, 0.006).astype(float)
    order = np.argsort(-roots[:, 1])
    for p, n in zip(roots[order], nor[order]):
        if n[1] < under:
            continue
        w = np.asarray(way(p, n), float) + rnd.normal(0, jitter, 3)
        w = w - n * (w @ n) * 0.85
        ln = (length(p) if callable(length) else length) * rnd.uniform(1 - vary, 1 + vary)
        if ln < 0.004:
            continue
        r = (radius(p) if callable(radius) else radius) * rnd.uniform(0.8, 1.2)
        pts, nn = comb(field, p, w, ln, steps, lift, gravity, sway, rnd, curl, stiff, free, turns)
        if float(field.value(pts[-1:])[0]) > stray or np.linalg.norm(pts[-1] - pts[0]) < 0.3 * ln:
            continue                                             # mèche échappée
        out.add(pts, r * np.interp(np.linspace(0, 1, steps + 1), np.linspace(0, 1, len(profile)), profile), nn, flat)
    return out.unbent(bend).combed()


def braid(points, radius, turns, normals=(0, 0, -1), seed=1, taper=0.55):
    """Tresse à trois brins le long d'une ligne."""
    axis = L.spline(points, max(int(turns * 14), 24))
    T, N, B = L.frames(axis, np.broadcast_to(np.asarray(normals, float), axis.shape))
    t = np.linspace(0, 1, len(axis))
    size = radius * (1 - (1 - taper) * t)
    out = Locks()
    for k in range(3):
        ph = math.tau * (t * turns + k / 3)
        x, y = np.sin(ph) * 0.62, np.sin(2 * ph) * 0.34
        P = axis + (B * x[:, None] + N * y[:, None]) * size[:, None]
        out.add(P, size * 0.56, N, 0.80)
    return out
