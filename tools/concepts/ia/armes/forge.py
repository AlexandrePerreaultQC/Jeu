"""La forge des armes proposées (numéros 51 et suivants) : ce qui bâtit une lame, une garde, un manche, une tôle
découpée, et ce qui les peint. Chaque arme a son script (e51_dague.py…), avec trois choix très différents :
  .1 « Fer des brumes » : acier corroyé, frêne, corde, cuir gris-bleu, entrelacs d'argent des forgerons du nord ;
  .2 « Guilde des hauts bourgs » : acier poli, laiton, cuir rouge sombre, lignes droites de l'art gothique ;
  .3 « Os, corne et mer » : os de baleine, corne, bronze vert-de-gris, cordages des gens de la côte.
Repère du jeu : la poignée à l'origine, la pointe vers -z ; +y est le dos de la main. Un tranchant seul regarde
vers +x (lames) ou vers -y (haches, marteaux, hallebardes). Rien ici ne dépend du nuanceur du jeu : un .glb et son
image suffisent, dans Godot comme dans Unreal."""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'habitants')]
import habitant as B  # noqa: E402  (bpy d'abord)
from habitant import *  # noqa: E402,F401,F403
import bmesh  # noqa: E402
from mathutils.geometry import delaunay_2d_cdt  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
import arsenal as Ar  # noqa: E402
import colportage as CP  # noqa: E402
import dessin as De  # noqa: E402
import metiers as J  # noqa: E402
import objets as O  # noqa: E402

X, Y, Z = np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])


# --- L'établi ----------------------------------------------------------------------------

def endroit(ob, angle):
    """Remet à l'endroit les petites coques (écailles, lames) que la bibliothèque a retournées : leurs bouts ne sont que pincés, elle
    les croit ouvertes. On soude pour compter, puis un morceau fermé doit avoir un volume positif."""
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    if n == 0:
        return 0
    co, tri, face = np.empty(len(me.vertices) * 3, F), np.empty(n * 3, np.int32), np.empty(n, np.int32)
    me.vertices.foreach_get('co', co)
    me.loop_triangles.foreach_get('vertices', tri)
    me.loop_triangles.foreach_get('polygon_index', face)
    co, tri = co.reshape(-1, 3).astype(float), tri.reshape(-1, 3)
    rows, cols = np.concatenate([tri[:, 0], tri[:, 1]]), np.concatenate([tri[:, 1], tri[:, 2]])
    count, part = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), (len(co), len(co))), directed=False)
    of = part[tri[:, 0]]
    _, weld = np.unique(np.column_stack([part, np.round(co / 1e-6)]), axis=0, return_inverse=True)      # par morceau : deux écailles qui se touchent restent deux
    t = weld.reshape(-1)[tri]
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    e = np.concatenate([t[ok][:, [0, 1]], t[ok][:, [1, 2]], t[ok][:, [2, 0]]])
    who = np.tile(of[ok], 3)
    key = np.sort(e, 1)
    _, i, c = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    free = np.bincount(who, c[i.reshape(-1)] % 2 == 1, count) / np.maximum(np.bincount(who, minlength=count), 1)
    mid = np.stack([np.bincount(of, co[tri][:, :, k].mean(1), count) for k in range(3)], 1) / np.maximum(np.bincount(of, minlength=count), 1)[:, None]
    q = co[tri] - mid[of][:, None]
    volume = np.bincount(of, np.einsum('ij,ij->i', q[:, 0], np.cross(q[:, 1], q[:, 2])) / 6, count)
    bad = (free < 0.02) & (volume < 0)
    turned = np.unique(face[bad[of]])
    if len(turned):
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm, faces=[bm.faces[k] for k in turned])
        bm.to_mesh(me)
        bm.free()
        if 'wn' in me.attributes:
            me.attributes.remove(me.attributes['wn'])
        forme.soft(ob, angle)
        print('REMIS à l\'endroit : %s, %d morceaux' % (ob.name, bad.sum()), flush=True)
    return int(bad.sum())


class Etabli:
    """Ce qu'on fabrique : des pièces nommées (listes d'objets), leurs recettes, leurs échantillons."""

    def __init__(self):
        forme.clear()
        L.FIELDS.clear()
        L.PLACES.clear()
        self.pieces, self.recipes, self.swatches, self.fine = {}, {}, {}, {}

    def add(self, piece, bag, name='metal', angle=40, sheets=()):
        """Un sac de pièces paramétrées (opus_lib.Kitbag) ; angle : au-delà, une arête reste vive."""
        parts, obs = bag.parts, []
        sheets = set(sheets) | getattr(bag, 'droit', set())
        for loose in (False, True):
            some = L.Kitbag()
            some.parts = {m: v for m, v in parts.items() if (m in sheets) == loose}
            made = some.objects('%s_%s_%d' % (piece, name, len(self.pieces.get(piece, []))), angle, not loose)
            if not loose:
                for ob in made:
                    endroit(ob, angle)
            obs += made
        bag.parts = {}
        self.pieces.setdefault(piece, []).extend(obs)
        return obs

    def put(self, piece, ob):
        """Une sculpture (opus_lib.Field.object)."""
        self.pieces.setdefault(piece, []).append(ob)
        return ob

    def cord(self, mat='corde', low=(84, 66, 42), high=(170, 144, 100), res=1.4, seed=3):
        self.swatches[mat] = T.Swatch(lambda t: M.cord(t, low, high, K.CORD, seed=seed), 0.1634, math.tau * K.CORD, res, wrap=True, lie='across')

    def finish(self, path, size=2048, samples=16, quick=False):
        """Peint tout dans une image et écrit path.png et path.glb. Les recettes reçoivent en plus t.E (1 sur une
        arête vive) et t.D (1 au fond d'un angle)."""
        edges = _edges([ob for obs in self.pieces.values() for ob in obs if ob.name not in L.FIELDS])
        recipes = {m: _with_edges(r, edges.get(m)) for m, r in self.recipes.items()}
        fine = self.fine
        return P.finish(self.pieces, path, recipes, self.swatches, size=size, samples=samples, quick=quick, ao=0.62, ao_distance=0.06,
                        density=lambda ob, p: np.full(len(p), fine.get(ob.material_slots[0].material.name, 1.0), F))


def _edges(obs, pace=0.0011):
    """{matière: (arbre des arêtes vives, arbre des angles rentrants)} des pièces paramétrées : les arêtes que
    l'éclairage garde vives (l'angle donné à Etabli.add), pas les pans d'une pièce ronde."""
    out = {}
    for ob in obs:
        me = ob.data
        sharp = me.attributes.get('sharp_edge')
        if sharp is None:
            continue
        on = np.empty(len(me.edges), bool)
        sharp.data.foreach_get('value', on)
        ends = np.empty(len(me.edges) * 2, np.int32)
        me.edges.foreach_get('vertices', ends)
        ends = ends.reshape(-1, 2)
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        nor, mid = np.empty(len(me.polygons) * 3), np.empty(len(me.polygons) * 3)
        me.polygons.foreach_get('normal', nor)
        me.polygons.foreach_get('center', mid)
        nor, mid = nor.reshape(-1, 3), mid.reshape(-1, 3)
        faces = {}
        edge = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('edge_index', edge)
        for f in me.polygons:
            for l in f.loop_indices:
                if on[edge[l]]:
                    faces.setdefault(int(edge[l]), []).append(f.index)
        for i, fs in faces.items():
            if len(fs) != 2:
                continue
            a, b = ends[i]
            convex = float((mid[fs[1]] - mid[fs[0]]) @ nor[fs[0]]) < 0
            k = max(int(np.linalg.norm(co[a] - co[b]) / pace), 1)
            pts = co[a] + (co[b] - co[a]) * (np.arange(k + 1) / k)[:, None]
            out.setdefault(me.materials[0].name, ([], []))[0 if convex else 1].append(pts)
    trees = {}
    for mat, (up, down) in out.items():
        trees[mat] = tuple(cKDTree(np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1)) if len(q) else None for q in (np.concatenate(v) if v else np.empty((0, 3)) for v in (up, down)))
    return trees


def _with_edges(recipe, trees, reach=0.0016):
    def paint(t):
        for name, tree in zip('ED', trees or (None, None)):
            if tree is None:
                value = np.zeros(len(t), F)
            else:
                d, _ = tree.query(t.P, distance_upper_bound=reach * 4, workers=-1)
                value = np.exp(-(np.minimum(d, 1.0) / reach) ** 2).astype(F)
            setattr(t, name, value)
        return recipe(t)
    return paint


# --- Ce qui bâtit ------------------------------------------------------------------------

def spread(n, *stops):
    """n valeurs lisses entre des repères (part de 0 à 1, valeur)."""
    x, y = np.array([s[0] for s in stops], float), np.array([s[1] for s in stops], float)
    return pchip(x, y, np.linspace(0, 1, n))


def pchip(x, y, q):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(x, y)(np.clip(q, x[0], x[-1]))


DEUX = [(0, 0, 0), (0.17, 0.62, 0), (0.34, 1.0, 0), (0.41, 1.0, 1.0), (0.5, 1.0, 1.0), (0.59, 1.0, 1.0), (0.66, 1.0, 0), (0.83, 0.62, 0), (1, 0, 0)]       # deux tranchants, une gouttière
LOSANGE = [(0, 0, 0), (0.16, 0.42, 0), (0.5, 1.0, 0), (0.84, 0.42, 0), (1, 0, 0)]                                                        # deux tranchants, une arête
DOS = [(0, 0.86, 0), (0.06, 1.0, 0), (0.13, 1.0, 0), (0.17, 0.9, 1.0), (0.24, 0.9, 1.0), (0.28, 0.92, 0), (0.60, 0.70, 0), (0.80, 0.42, 0), (1, 0, 0)]     # un dos, un tranchant vers +x


def lame(bag, mat, dist, left, right, thick, ring=DEUX, fuller=0.0, z0=0.0, lift=0.0, sweep=0.0):
    """Lame : dist, distances depuis z0 vers la pointe ; left, right : x des deux bords ; thick : épaisseur (m) ;
    ring : [(place d'un bord à l'autre, part de l'épaisseur, part de la gouttière)] ; fuller : creux de la gouttière à
    chaque distance (0 à 1) ; sweep : y ajouté à chaque distance."""
    n = len(dist)
    left, right, thick, fuller, sweep = (np.broadcast_to(np.asarray(v, float), (n,)) for v in (left, right, thick, fuller, sweep))
    top = [(u, k, f) for u, k, f in ring]
    under = [(u, -k, f) for u, k, f in ring[::-1] if not (k == 0 and u in (0, 1))]
    loop = top + under
    U = np.array([q[0] for q in loop])
    Kk = np.array([q[1] for q in loop])
    Ff = np.array([q[2] for q in loop])
    G = np.empty((n, len(loop), 3))
    G[..., 0] = left[:, None] + (right - left)[:, None] * U[None]
    G[..., 1] = thick[:, None] / 2 * Kk[None] * (1 - Ff[None] * fuller[:, None]) + lift + sweep[:, None]
    G[..., 2] = z0 - np.asarray(dist, float)[:, None]
    ref = G[n // 3]
    V = L.arc_length(np.vstack([ref, ref[:1]]))
    bag.grid(mat, G, np.asarray(dist, float), V, closed=True, caps=True, grads=np.tile(np.abs(2 * U - 1), n))


def fuseau(bag, mat, z, wide, thick, sides=12, power=2.0, y=0.0, x=0.0):
    """Manche ou soie : section ovale (demi-largeur en x, demi-épaisseur en y) le long de z."""
    z = np.asarray(z, float)
    y, x = np.broadcast_to(np.asarray(y, float), z.shape), np.broadcast_to(np.asarray(x, float), z.shape)
    J.section(bag, mat, np.stack([x, y, z], 1), wide, thick, (0, 1.0, 0), sides, power=power)


def bague(bag, mat, z, profile, sides=16, flat=1.0, y=0.0, x=0.0):
    """Virole tournée autour du manche : profile = [(rayon, distance le long de z)...] ; flat : aplatie en y."""
    O.lathe(bag, mat, (x, y, z), (0, 0, 1.0), profile, sides, (1.0, 0, 0), wobble=(lambda t, k: 1 / np.sqrt(np.cos(t) ** 2 + (np.sin(t) / flat) ** 2)) if flat != 1.0 else None)


def ruban(bag, mat, z0, z1, wide, thick, radius, sides=12, flat=1.0, way=1, tilt=0.0, x=0.0, y=0.0):
    """Lanière de cuir enroulée en biais : chaque tour couvre le bord du précédent. radius(z) : demi-largeur de
    l'âme ; flat : son épaisseur, en part ; wide : largeur de la lanière."""
    pitch = wide * 0.80
    turns = (z1 - z0 - wide * 0.6) / pitch
    n = max(int(round(turns * sides)), 6)
    a = np.linspace(0, turns * math.tau, n + 1)
    mid = z0 + wide * 0.3 + pitch * a / math.tau
    cols = [(-0.5, 0.05), (-0.47, 0.95), (-0.1, 0.92), (0.5, 0.12)]
    G = np.empty((n + 1, len(cols), 3))
    for k, (w, h) in enumerate(cols):
        z = np.clip(mid + w * wide, z0, z1)
        r = np.asarray(radius(z), float)
        G[:, k, 0] = x + np.cos(way * a) * (r + h * thick)
        G[:, k, 1] = y + np.sin(way * a) * (r * flat + h * thick)
        G[:, k, 2] = z
    S = L.arc_length(G[:, 1])
    bag.grid(mat, G, S, np.array([w * wide for w, _ in cols]))


def fil(bag, mat, z0, z1, cord, radius, sides=12, flat=1.0, y=0.0, x=0.0, smooth=False):
    """Ficelle ou fil de métal enroulé serré : un bourrelet par tour (la recette « torons » peint les brins) ;
    smooth : longue ligature, un fourreau lisse dont seule l'image montre les tours (bien moins de triangles)."""
    turns = max(int(round((z1 - z0) / (2 * cord))), 1)
    if smooth:
        z = np.linspace(z0, z1, max(int((z1 - z0) / 0.030), 2) + 1)
        z = np.concatenate([[z0], z0 + (z[1:-1] - z0), [z1]])
        rr = np.asarray(radius(z), float) + cord * 1.5
        rr[0], rr[-1] = radius(z0) + cord * 0.9, radius(z1) + cord * 0.9
        z = np.insert(z, [1, len(z) - 1], [z0 + cord, z1 - cord])
        rr = np.insert(rr, [1, len(rr) - 1], [radius(z0) + cord * 1.5, radius(z1) + cord * 1.5])
        a = np.arange(sides) / sides * math.tau
        G = np.empty((len(z), sides, 3))
        G[..., 0] = x + rr[:, None] * np.cos(a)
        G[..., 1] = y + (rr - radius(z) * (1 - flat))[:, None] * np.sin(a)
        G[..., 2] = z[:, None]
        bag.grid(mat, G, z - z0, np.linspace(0, 1, sides + 1) * math.tau * float(np.mean(rr)), closed=True, caps=True)
        return
    z = np.linspace(z0, z1, turns * 2 + 1)
    r = np.asarray(radius(z), float) + np.where(np.arange(len(z)) % 2, cord * 1.75, cord * 0.55)
    a = np.arange(sides) / sides * math.tau
    G = np.empty((len(z), sides, 3))
    G[..., 0] = x + r[:, None] * np.cos(a)
    G[..., 1] = y + (r - radius(z) * (1 - flat))[:, None] * np.sin(a)
    G[..., 2] = z[:, None]
    bag.grid(mat, G, z - z0, np.linspace(0, 1, sides + 1) * math.tau * float(np.mean(r)), closed=True, caps=True)


class Branche:
    """Une pièce longue et courbe, de section ovale : bois d'arc, côte de baleine, crosse. wide et thick : demi-largeur
    et demi-épaisseur à l'abscisse s (m, depuis le premier point) ; up : le côté mince."""

    def __init__(self, points, wide, thick, up=(0, 1.0, 0), sides=12, power=2.2, n=240):
        self.P = L.spline(points, n)
        self.S = L.arc_length(self.P)
        self.long = float(self.S[-1])
        self.wide, self.thick, self.up, self.sides, self.power = wide, thick, up, sides, power

    def at(self, s, x=0.0, y=0.0):
        """Le point à l'abscisse s, décalé de x en travers et de y dans l'épaisseur."""
        s = np.asarray(s, float)
        o = np.stack([np.interp(s, self.S, self.P[:, k]) for k in range(3)], -1)
        n, b = self.sens(s)
        return o + n * np.asarray(y, float)[..., None] + b * np.asarray(x, float)[..., None]

    def way(self, s):
        s = np.asarray(s, float)
        a, b = np.clip(s - 0.004, 0, self.long), np.clip(s + 0.004, 0, self.long)
        return L.unit(np.stack([np.interp(b, self.S, self.P[:, k]) - np.interp(a, self.S, self.P[:, k]) for k in range(3)], -1))

    def sens(self, s):
        """(épaisseur, travers) à l'abscisse s."""
        t = self.way(s)
        up = np.broadcast_to(np.asarray(self.up, float), t.shape)
        n = L.unit(up - t * (up * t).sum(-1, keepdims=True))
        return n, np.cross(t, n)

    def anneaux(self, bag, mat, s, grow, sides=0, power=0.0, size=1.0, caps=True):
        """Des sections de plus en plus loin, grossies de grow (m) ; size : à l'échelle (près de 0 pour fermer un bout)."""
        s, grow = np.asarray(s, float), np.broadcast_to(np.asarray(grow, float), np.shape(s))
        sides, power = sides or self.sides, power or self.power
        q = np.arange(sides) / sides * math.tau
        x, y = np.sign(np.cos(q)) * np.abs(np.cos(q)) ** (2 / power), np.sign(np.sin(q)) * np.abs(np.sin(q)) ** (2 / power)
        n, b = self.sens(s)
        W, H = (self.wide(s) + grow) * size, (self.thick(s) + grow) * size
        o = np.stack([np.interp(s, self.S, self.P[:, k]) for k in range(3)], -1)
        G = o[:, None] + b[:, None] * (x[None] * W[:, None])[..., None] + n[:, None] * (y[None] * H[:, None])[..., None]
        V = np.linspace(0, 1, sides + 1) * math.tau * float(np.max((W + H) / 2))
        S = s - s[0] + np.concatenate([[0], np.cumsum(np.abs(np.diff(W)))]) * (0 if caps else 1)
        bag.grid(mat, G if caps else np.roll(G[:, ::-1], 1, 1), S, V if caps else -V, closed=True, caps=caps)

    def tronc(self, bag, mat, a=0.0, b=None, n=16, grow=0.0, sides=0, cut=0.42):
        """Le corps de la pièce ; cut : longueur au-delà de laquelle son image est coupée en morceaux (une longue
        bande à elle seule gaspille l'image)."""
        s = np.linspace(a, self.long if b is None else b, n)
        k = max(int(math.ceil((s[-1] - s[0]) / cut)), 1)
        marks = np.unique(np.round(np.linspace(0, n - 1, k + 1)).astype(int))
        bag.droit = getattr(bag, 'droit', set()) | {mat}                     # des tubes ouverts : déjà tournés du bon côté
        for i, j in zip(marks, marks[1:]):
            q, size = s[i:j + 1], np.ones(j + 1 - i)
            if i == 0:
                q, size = np.concatenate([[q[0], q[0]], q[1:]]), np.concatenate([[0.02], size])
            if j == n - 1:
                q, size = np.append(q, q[-1]), np.append(size, 0.02)
            self.anneaux(bag, mat, q, grow, sides, size=size, caps=False)

    def helice(self, bag, mat, a, b, turns, wire, way=1, over=0.0, sides=4, per=14, start=0.0):
        """Fil enroulé lâche de a à b, posé sur la pièce (over : ce qui l'en sépare)."""
        q = np.linspace(0, turns * math.tau, max(int(turns * per), 4) + 1)
        s = a + (b - a) * q / q[-1]
        co, si = np.cos(start + way * q), np.sin(start + way * q)
        e = 2 / self.power
        L.tube(bag, mat, self.at(s, np.sign(co) * np.abs(co) ** e * (self.wide(s) + over), np.sign(si) * np.abs(si) ** e * (self.thick(s) + over)), wire, sides)

    def ligature(self, bag, mat, a, b, cord=0.0022, sides=0):
        """Ficelle serrée de a à b (recette torons, pas de 2 fois cord)."""
        m = max(int((b - a) / 0.030), 1)
        s = np.concatenate([[a, a + cord], np.linspace(a + cord, b - cord, m + 1)[1:-1], [b - cord, b]])
        self.anneaux(bag, mat, s, np.concatenate([[cord * 0.4], np.full(len(s) - 2, cord * 1.5), [cord * 0.4]]), sides)

    def virole(self, bag, mat, s, profile, sides=0):
        """Bague moulurée : [(ce qui dépasse, distance depuis s)…]."""
        self.anneaux(bag, mat, [s + d for _, d in profile], [g for g, _ in profile], sides)


def octo(a, sides=8):
    """Rayon d'un manche à pans, en part, dans la direction a (un sommet vers +x)."""
    w = math.pi / sides
    return math.cos(w) / np.cos(np.mod(a, 2 * w) - w)


def torsade(bag, mat, points, r, twist, sides=4, n=24, flat=1.0):
    """Barre carrée tordue à chaud."""
    L.tube(bag, mat, points, r, sides, n, twist=twist, flat=flat)


def plume(bag, mat, foot, way, normal, long, wide, thick=0.004, bend=0.0, rows=6, sides=6):
    """Une plume de métal ou d'os : pied fin, limbe large, pointe en biais ; bend : flèche vers le côté."""
    w, n = L.unit(np.asarray(way, float)), np.asarray(normal, float)
    n = L.unit(n - w * (n @ w))
    e = np.cross(w, n)
    u = np.linspace(0, 1, rows)
    P_ = np.asarray(foot, float) + w * (u * long)[:, None] + e * (bend * u ** 2)[:, None] - n * (0.10 * long * u ** 2 * 0)[:, None]
    big = np.interp(u, [0, 0.12, 0.45, 0.80, 0.94, 1.0], [0.30, 0.62, 1.0, 0.86, 0.45, 0.03]) * wide / 2
    J.section(bag, mat, P_, big, thick / 2 * np.interp(u, [0, 0.5, 1.0], [1.0, 0.8, 0.25]), n, sides, power=1.35)


def helice(bag, mat, z0, z1, turns, radius, wire, sides=4, flat=1.0, start=0.0, way=1, per=12):
    """Fil enroulé lâche autour du manche. radius(z) : demi-largeur ; flat : épaisseur du manche, en part."""
    a = np.linspace(0, turns * math.tau, max(int(turns * per), 4) + 1)
    z = z0 + (z1 - z0) * a / a[-1]
    r = np.asarray(radius(z), float) + 0 * z
    L.tube(bag, mat, np.stack([np.cos(start + way * a) * r, np.sin(start + way * a) * r * flat, z], 1), wire, sides)


def pique(bag, mat, foot, way, half, long, sides=4, ref=(0, 0, 1), belly=0.5, mid=0.5):
    """Pointe à pans : belly, sa largeur à la distance mid (0,5 et 0,5 : toute droite)."""
    O.lathe(bag, mat, foot, way, [(half, 0.0), (half * belly, long * mid), (0.0005, long)], sides, ref)


def rivet(bag, mat, at, way, r=0.0035, high=0.55, sides=7):
    K.dome(bag, mat, at, way, r, high, sides, 2)


def anneau(bag, mat, at, axis, r, wire, n=16, sides=6, squash=1.0, up=None):
    """Anneau de fil rond."""
    a, u, w = O.basis(axis, up if up is not None else (0, 1, 0.02))
    q = np.arange(n) / n * math.tau
    K.closed_tube(bag, mat, np.asarray(at, float) + np.cos(q)[:, None] * u * r * squash + np.sin(q)[:, None] * w * r, wire, sides, a)


def inside(P, poly):
    """Vrai pour les points (n, 2) dans le contour fermé poly."""
    x, y = P[:, 0], P[:, 1]
    out = np.zeros(len(P), bool)
    a = np.asarray(poly, float)
    b = np.roll(a, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b):
        cut = (y0 > y) != (y1 > y)
        if cut.any():
            out ^= cut & (x < (x1 - x0) * (y - y0) / ((y1 - y0) if y1 != y0 else 1e-12) + x0)
    return out


def bord(P, poly):
    """Distance de chaque point (n, 2) au contour fermé."""
    a = np.asarray(poly, float)
    d = np.roll(a, -1, 0) - a
    best = np.full(len(P), 1e9)
    for p, e in zip(a, d):
        w = P - p
        t = np.clip((w @ e) / max(e @ e, 1e-15), 0, 1)
        best = np.minimum(best, np.hypot(w[:, 0] - t * e[0], w[:, 1] - t * e[1]))
    return best


def loin(P, line):
    """Distance de chaque point (n, 2) à une ligne ouverte."""
    a = np.asarray(line, float)
    best = np.full(len(P), 1e9)
    for p, e in zip(a[:-1], np.diff(a, axis=0)):
        w = P - p
        t = np.clip((w @ e) / max(e @ e, 1e-15), 0, 1)
        best = np.minimum(best, np.hypot(w[:, 0] - t * e[0], w[:, 1] - t * e[1]))
    return best


def tole(bag, mat, outline, half, at=(0, 0, 0), axes=(Z, Y, X), holes=(), pace=0.012, step=0.005, grads=None, seed=1, rails=()):
    """Tôle épaisse découpée. outline : contour fermé (x, y) ; holes : jours percés ; half(x, y) : demi-épaisseur
    en chaque point (0 sur un tranchant) ; axes : où vont x, y et l'épaisseur ; pace : écart des points du dedans ;
    step : écart des points du contour (0 : le contour tel quel) ; rails : lignes du dedans où passe une arête
    (le haut d'un biseau), que le maillage suit."""
    loops = [np.asarray(q, float) for q in (outline, *holes)]
    if step:
        loops = [_corners(q, step) for q in loops]
    lo, hi = loops[0].min(0), loops[0].max(0)
    rnd = np.random.default_rng(seed)
    nx, ny = (int(max((hi - lo)[k] / pace, 0)) for k in (0, 1))
    gx, gy = np.meshgrid(lo[0] + pace * (np.arange(nx + 1) + 0.5), lo[1] + pace * (np.arange(ny + 1) + 0.5))
    gx = gx + (np.arange(ny + 1) % 2)[:, None] * pace * 0.5
    inner = np.stack([gx.ravel(), gy.ravel()], 1) + rnd.normal(0, pace * 0.03, (gx.size, 2))
    keep = inside(inner, loops[0]) & (bord(inner, loops[0]) > pace * 0.42)
    for q in loops[1:]:
        keep &= ~inside(inner, q) & (bord(inner, q) > pace * 0.42)
    rails = [np.asarray(q, float) for q in rails]
    rails = [q[inside(q, loops[0]) & (bord(q, loops[0]) > pace * 0.12)] for q in rails]
    for q in rails:
        keep &= cKDTree(even_line(q, pace * 0.3)).query(inner)[0] > pace * 0.42
    inner = inner[keep]
    pts, edges, base = [], [], 0
    for q in loops:
        n = len(q)
        pts.append(q)
        edges += [(base + i, base + (i + 1) % n) for i in range(n)]
        base += n
    for q in rails:
        pts.append(q)
        edges += [(base + i, base + i + 1) for i in range(len(q) - 1)]
        base += len(q)
    pts = np.vstack(pts + [inner])
    vs, _, fs, _, _, _ = delaunay_2d_cdt([tuple(p) for p in pts], edges, [], 0, 1e-7)
    V2 = np.array([(v[0], v[1]) for v in vs])
    tri = np.array([f for f in fs if len(f) == 3])
    c = V2[tri].mean(1)
    good = inside(c, loops[0])
    for q in loops[1:]:
        good &= ~inside(c, q)
    tri = tri[good]
    d1, d2 = V2[tri[:, 1]] - V2[tri[:, 0]], V2[tri[:, 2]] - V2[tri[:, 0]]
    turned = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0] < 0
    tri[turned] = tri[turned][:, ::-1]
    tri = tri[np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) > 1e-10]
    h = np.maximum(np.asarray(half(V2[:, 0], V2[:, 1]), float), 0.0)
    a, b, n = (np.asarray(v, float) for v in axes)
    at = np.asarray(at, float)
    flat = at + V2[:, :1] * a + V2[:, 1:] * b
    N = len(V2)
    thin = h < 1.5e-4
    low = np.where(thin, np.arange(N), np.arange(N) + N)     # sur un tranchant, les deux faces se touchent
    verts = np.vstack([flat + h[:, None] * n, flat - h[:, None] * n])
    faces, uvs = [], []
    for f in tri:
        faces.append(tuple(f))
        uvs += [tuple(V2[i]) for i in f]
        faces.append(tuple(low[f[::-1]]))
        uvs += [(V2[i][0], V2[i][1] + 10.0) for i in f[::-1]]
    count = {}
    for f in tri:
        for i, j in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            count[(i, j)] = 1
    rim = [e for e in count if (e[1], e[0]) not in count]
    after = {i: j for i, j in rim}
    todo, start = set(after), None
    while todo:
        i = min(todo)
        s = 0.0
        while i in todo:
            todo.discard(i)
            j = after[i]
            ln = float(np.linalg.norm(V2[j] - V2[i]))
            if not (thin[i] and thin[j]):
                quad = [j, i, low[i], low[j]]
                uv = [(s + ln, 20 + h[j]), (s, 20 + h[i]), (s, 20 - h[i]), (s + ln, 20 - h[j])]
                keep = [k for k in range(4) if quad[k] not in quad[:k]]
                if len(keep) > 2:
                    faces.append(tuple(quad[k] for k in keep))
                    uvs += [uv[k] for k in keep]
            s += ln
            i = j
    g = np.zeros(N) if grads is None else np.asarray(grads(V2[:, 0], V2[:, 1]), float)
    bag.add(mat, verts, faces, uvs, np.concatenate([g, g]))
    return V2, tri


def even_line(P, gap):
    return De.even(P, gap, False)


def decale(P, d, toward, gap=0.0):
    """La ligne ouverte P, décalée de d (m) du côté du point toward ; gap : écart de ses points."""
    P = np.asarray(P, float)
    T_ = L.unit(np.gradient(P, axis=0))
    N_ = np.stack([T_[:, 1], -T_[:, 0]], 1)
    k = len(P) // 2
    way = 1.0 if (np.asarray(toward, float) - P[k]) @ N_[k] > 0 else -1.0
    Q = P + N_ * way * d
    return De.even(Q, gap, False) if gap else Q


def _corners(P, step):
    """Contour découpé en pas d'au plus step, ses coins gardés."""
    out = []
    for a, b in zip(P, np.roll(P, -1, 0)):
        k = max(int(math.ceil(float(np.linalg.norm(b - a)) / step)), 1)
        out += [a + (b - a) * i / k for i in range(k)]
    out = np.array(out)
    gap = np.linalg.norm(out - np.roll(out, 1, 0), axis=1)
    return out[gap > step * 0.12]


def garnitures(e, piece, spans, mat, cord, r, sides=14, wide=0.0320, tie=0.020, low=0.0025):
    """Les gaines de cuir où se posent les mains, leurs ligatures aux deux bouts. spans : [(début, fin)…] le long de z."""
    bag = L.Kitbag()
    for a, b in spans:
        ruban(bag, mat, a + tie * 0.8, b - tie * 0.8, wide, 0.0032, lambda q: r + 0 * q, sides, 1.0)
        for z0 in (a, b - tie):
            fil(bag, cord, z0, z0 + tie, low, lambda q: r + 0.0006 + 0 * q, sides)
    e.add(piece, bag, 'prises', 42)


def balanes(e, piece, spots, seed=4):
    """Balanes (petits cônes creux) : spots = [(point, normale, taille)…]."""
    bag = L.Kitbag()
    rnd = np.random.default_rng(seed)
    for at, n, size in spots:
        w = np.asarray(n, float) + rnd.normal(0, 0.10, 3)
        side = X if abs(L.unit(w)[0]) < 0.8 else Y
        O.lathe(bag, 'balane', at, w, [(size, -0.2 * size), (size * 0.86, size * 0.40), (size * 0.62, size * 0.80), (size * 0.50, size * 0.84), (size * 0.34, size * 0.45)], 7, side, wobble=lambda t, j: 1 + 0.10 * np.cos(t * 4 + 1))
    e.add(piece, bag, 'balanes', 40)
    e.swatches['balane'] = T.Swatch(M.barnacle_tile((214, 206, 188), (128, 118, 104), (34, 30, 30), 2), 0.016, 0.045, 1.3, unit=True, lie='across')


def flotteur(bag, c, r, axis=Z, ribs=6, cord=0.0023, sides=5):
    """Boule de verre des pêcheurs dans son filet (recette verre_marin)."""
    c = np.asarray(c, float)
    a, u, w = O.basis(axis)
    K.ball(bag, 'verre_flotteur', c, r * 0.955, axis, 8, 16)      # à peindre avec VERRE_MARIN
    for k in range(ribs):
        t = math.tau * k / ribs
        out = math.cos(t) * u + math.sin(t) * w
        q = np.linspace(0.30, math.pi - 0.12, 10)
        L.tube(bag, 'corde', c + r * (np.sin(q)[:, None] * out - np.cos(q)[:, None] * a), cord, sides, ref=K.CORD)
    for q in (0.95, 1.62, 2.25):
        anneau(bag, 'corde', c - a * r * math.cos(q), a, r * math.sin(q), cord, 14, sides)


def bomber(bag, f, mats=None):
    """Bombe ce que contient le sac : z += f(x, y) (une planche plate devient la joue d'un bouclier)."""
    for mat, (vs, _, _, _) in bag.parts.items():
        if mats is None or mat in mats:
            for v in vs:
                v[:, 2] += np.asarray(f(v[:, 0].astype(float), v[:, 1].astype(float)), F)
    return bag


def tranches(outline, cuts):
    """Un contour fermé coupé en bandes debout aux abscisses cuts : [contour…] (des planches)."""
    P = np.asarray(outline, float)

    def moitie(P, x, way):
        out = []
        for a, b in zip(P, np.roll(P, -1, 0)):
            ia, ib = way * (a[0] - x) >= 0, way * (b[0] - x) >= 0
            if ia:
                out.append(a)
            if ia != ib:
                out.append(a + (b - a) * (x - a[0]) / (b[0] - a[0]))
        return np.array(out)
    return [moitie(moitie(P, a, 1), b, -1) for a, b in zip(cuts, cuts[1:])]


def bande(bag, mat, points, out, wide, thick=0.0026, n=0):
    """Sangle : une ligne, sa normale en chaque point (ou une seule), demi-largeur (seule ou par point). S le long, V en travers."""
    P_ = np.asarray(points, float)
    N_ = np.broadcast_to(np.asarray(out, float), P_.shape)
    if n:
        s = L.arc_length(P_)
        q = np.linspace(0, s[-1], n)
        P_, N_ = L.spline(points, n), np.stack([np.interp(q, s, N_[:, k]) for k in range(3)], 1)
    T_ = L.unit(np.gradient(P_, axis=0))
    N_ = L.unit(N_ - T_ * (N_ * T_).sum(1, keepdims=True))
    B_ = np.cross(T_, N_)
    w = np.broadcast_to(np.asarray(wide, float), len(P_))[:, None]
    h = thick / 2
    G = np.stack([P_ - B_ * w - N_ * h, P_ - B_ * w + N_ * h * 0.4, P_ - B_ * w * 0.86 + N_ * h, P_ + B_ * w * 0.86 + N_ * h, P_ + B_ * w + N_ * h * 0.4, P_ + B_ * w - N_ * h], 1)
    m = float(w.mean())
    bag.grid(mat, G, L.arc_length(P_), np.array([-m, -m, -m * 0.86, m * 0.86, m, m, 3 * m]), closed=True, caps=True)


def enarmes(e, piece, cuir_, metal, dos, corde=None, x=(-0.078, 0.104)):
    """Ce qui tient un bouclier au bras : une boucle de cuir pour l'avant-bras, une poignée pour la main, deux pattes
    rivées et une boucle. dos(x, y) : le z de l'envers. Avec corde : tout en cordage."""
    bag = L.Kitbag()
    a = np.linspace(0, math.pi, 9)
    for x0, w, r, h in ((x[0], 0.0230, 0.070, 0.092),):
        z0 = max(dos(x0, 0.08), dos(x0, -0.08))
        arc_ = np.stack([0 * a + x0, r * np.cos(a), z0 + h * np.sin(a) ** 0.8], 1)
        nrm = np.stack([0 * a, np.cos(a), np.sin(a)], 1)
        for sg, i in ((1, 0), (-1, -1)):                                   # les pattes couchées sur l'envers
            tab = np.array([[x0, sg * (r + 0.052), dos(x0, sg * (r + 0.052)) + 0.0014], [x0, sg * (r + 0.026), dos(x0, sg * (r + 0.026)) + 0.0014], [x0, sg * (r + 0.004), z0 + 0.0030]])
            arc_ = np.vstack([tab, arc_]) if i == 0 else np.vstack([arc_, tab[::-1]])
            nrm = np.vstack([[[0, 0, 1.0]] * 2 + [[0, 0.7, 0.7]], nrm]) if i == 0 else np.vstack([nrm, [[0, -0.7, 0.7]] + [[0, 0, 1.0]] * 2])
        if corde:
            for dx in (-0.0140, -0.0047, 0.0047, 0.0140):
                L.tube(bag, corde, L.spline(arc_ + [dx, 0, 0.0030], 13), 0.0052, 4, ref=K.CORD)
        else:
            bande(bag, cuir_, arc_, nrm, w, 0.0040)
            for sg in (-1, 1):
                for dx in (-0.010, 0.010):
                    y0 = sg * (r + 0.040)
                    rivet(bag, metal, (x0 + dx, y0, dos(x0 + dx, y0) + 0.0040), Z, 0.0048, 0.6, 7)
    x0 = x[1]
    z0 = max(dos(x0, 0.075), dos(x0, -0.075))
    grip = [(x0, -0.0860, z0 - 0.002), (x0, -0.0800, z0 + 0.030), (x0, -0.0560, z0 + 0.058), (x0, 0.0, z0 + 0.066), (x0, 0.0560, z0 + 0.058), (x0, 0.0800, z0 + 0.030), (x0, 0.0860, z0 - 0.002)]
    if corde:
        L.tube(bag, corde, L.spline(grip, 18), 0.0105, 6, ref=K.CORD)
    else:
        L.tube(bag, cuir_, L.spline(grip, 17), np.interp(np.linspace(0, 1, 17), [0, 0.2, 0.5, 0.8, 1], [0.0085, 0.0105, 0.0135, 0.0105, 0.0085]), 8)
        for sg in (-1, 1):
            O.lathe(bag, metal, (x0, sg * 0.0860, z0 - 0.003), Z, [(0.0190, 0.0), (0.0185, 0.0040), (0.0120, 0.0062), (0.0090, 0.0120)], 10, X)
    e.add(piece, bag, 'enarmes', 44)


def peint(t, bois, teinte, seed=0, eclat=0.35, joints=None):
    """Peinture posée sur du bois : elle s'écaille dans le fil, sur les arêtes et le long des joints. Rend (couleur, usure)."""
    n = bruit(t, 34, 4, seed) + 0.55 * bruit(t, 110, 2, seed + 1)
    use = L.step(0.62 - eclat, 0.92 - eclat, n + 0.55 * t.E + (0 if joints is None else joints * 0.45))
    c = np.asarray(teinte, F) * (1 + 0.13 * bruit(t, 11, 3, seed + 2) + 0.05 * bruit(t, 240, 1, seed + 3))[:, None]
    bord_ = L.step(0.02, 0.35, use) * L.step(1.0, 0.65, use)
    return L.mix(c * (1 - 0.25 * bord_)[:, None], bois, use), use


def etoile(bag, mat, at, normal, r, up=Y, turn=0.3, seed=1):
    """Une étoile de mer collée à plat : cinq bras un peu tordus."""
    rnd = np.random.default_rng(seed)
    n = L.unit(np.asarray(normal, float))
    u = L.unit(np.asarray(up, float) - n * (np.asarray(up, float) @ n))
    v = np.cross(n, u)
    o = np.asarray(at, float)
    for k in range(5):
        a = turn + math.tau * k / 5 + rnd.uniform(-0.10, 0.10)
        b = a + rnd.uniform(-0.35, 0.35)
        d0, d1 = u * math.cos(a) + v * math.sin(a), u * math.cos(b) + v * math.sin(b)
        J.section(bag, mat, [tuple(o + n * r * 0.10), tuple(o + d0 * r * 0.42 + n * r * 0.10), tuple(o + d0 * r * 0.58 + d1 * r * 0.24 + n * r * 0.07), tuple(o + d0 * r * 0.58 + d1 * r * 0.44 + n * r * 0.03)],
                  np.array([0.24, 0.17, 0.11, 0.02]) * r, np.array([0.15, 0.12, 0.08, 0.02]) * r, tuple(n), 7)


def verre_marin(u, v):
    """Verre soufflé vert de mer : fond sombre, bulles, reflet du ciel (un échantillon, une boule)."""
    P_ = np.stack([np.cos(u * math.tau) * np.sin(v * math.pi), np.sin(u * math.tau) * np.sin(v * math.pi), np.cos(v * math.pi)], 1).astype(F)
    n = L.fbm(P_, 2.2, 3, 5)
    c = L.mix((16, 62, 58), (66, 150, 128), np.clip(0.42 + 0.55 * n, 0, 1))
    d1, _, k = L.cells(P_, 6.0, 9)
    c = L.mix(c, (168, 222, 200), L.step(0.10, 0.05, d1) * 0.6)
    ciel = np.exp(-(((P_[:, 1] - 0.80) / 0.20) ** 2)) * np.exp(-(((P_[:, 0] + 0.25) / 0.30) ** 2))
    return L.mix(c, (236, 250, 244), ciel * 0.85)


VERRE_MARIN = lambda: T.Swatch(verre_marin, 0.10, 0.16, 1.2, unit=True, lie='across')


def chaine(bag, mat, points, long, wire, sides=5, n=10):
    """Maillons d'une chaîne le long d'une ligne ; long : longueur d'un maillon."""
    P_ = np.asarray(points, float)
    s = L.arc_length(P_)
    k = max(int(s[-1] / (long * 0.72)), 1)
    for i in range(k):
        at = (i + 0.5) / k * s[-1]
        c = np.array([np.interp(at, s, P_[:, j]) for j in range(3)])
        d = np.array([np.interp(min(at + 0.01, s[-1]), s, P_[:, j]) for j in range(3)]) - np.array([np.interp(max(at - 0.01, 0), s, P_[:, j]) for j in range(3)])
        d = L.unit(d)
        side = L.unit(np.cross(d, (0.3, 1.0, 0.2)))
        side = side if i % 2 else np.cross(d, side)
        q = np.arange(n) / n * math.tau
        pw = lambda v: np.sign(v) * np.abs(v) ** 0.8
        K.closed_tube(bag, mat, c + d * (pw(np.cos(q)) * long / 2)[:, None] + side * (pw(np.sin(q)) * long * 0.30)[:, None], wire, sides, np.cross(d, side))


def houppe(bag, mat, z0, long, r0, r1, n=22, flat=1.0, seed=3):
    """Frange de laine ou de crin sous un fer : elle retombe vers +z, un peu évasée, mèches inégales."""
    rnd = np.random.default_rng(seed)
    a = np.arange(n) / n * math.tau
    rows = []
    for k, (w, r) in enumerate(((0.0, r0), (0.10, r0 * 1.16), (0.55, (r0 + r1) / 2 * 1.06), (1.0, r1), (0.93, r1 * 0.72), (0.35, r0 * 0.7))):
        z = z0 + long * w * (1 + (rnd.uniform(-0.16, 0.10, n) if 2 < k < 5 else 0))
        q = r * (1 + (rnd.uniform(-0.10, 0.10, n) if k > 1 else 0))
        rows.append(np.stack([np.cos(a) * q, np.sin(a) * q * flat, np.broadcast_to(z, (n,))], 1))
    G = np.array(rows)
    bag.grid(mat, G, np.array([0, 0.10, 0.55, 1.0, 1.10, 1.7]) * long, np.linspace(0, 1, n + 1) * math.tau * r1, closed=True, caps=False)


def loup(g, o, fwd, side, up, k=1.0, garde=0.0):
    """Sculpte une tête de loup à la gueule entrouverte dans le volume g. o : le milieu du crâne ; fwd : vers le museau ;
    up : vers le dessus du crâne ; k : échelle (1 : un pommeau, 8 cm du museau à la nuque) ; garde : longueur du cou.
    Rend at(f, s, h), un point dans le repère de la tête."""
    o, fwd, side, up = (np.asarray(v, float) for v in (o, fwd, side, up))
    at = lambda f, s, h: tuple(o + k * (fwd * f + side * s + up * h))
    plat = lambda part: (tuple(side), part)
    path = lambda pts, rr, bl, n, **kw: g.path(pts, [r * k for r in rr], bl * k, n, **kw)
    ell = lambda c, r, bl, **kw: g.ell(c, tuple(np.abs(fwd) * r[0] * k + np.abs(side) * r[1] * k + np.abs(up) * r[2] * k), bl * k, **kw)
    path([at(0.002, 0, -0.0270), at(0.001, 0, -0.0200), at(-0.002, 0, -0.008)], [0.0232, 0.0230, 0.0226], 0.006, 10, flat=plat(0.93))
    if garde:
        path([at(-0.002, 0, -0.002), at(-0.002 - garde, 0, -0.004)], [0.0222, 0.0225], 0.006, 12, flat=plat(0.95))
    ell(at(-0.002, 0, 0.004), (0.0245, 0.0225, 0.0200), 0.007)
    path([at(0.012, 0, 0.0065), at(0.028, 0, 0.0050), at(0.043, 0, 0.0040)], [0.0135, 0.0112, 0.0092], 0.0050, 14, flat=plat(0.90))
    ell(at(0.0480, 0, 0.0085), (0.0046, 0.0066, 0.0044), 0.0012)
    path([at(0.002, 0, -0.0170), at(0.020, 0, -0.0215), at(0.037, 0, -0.0220)], [0.0125, 0.0088, 0.0062], 0.0040, 12, flat=plat(0.92))
    for s in (-1, 1):
        path([at(0.004, s * 0.0085, 0.0205), at(0.013, s * 0.0110, 0.0180), at(0.021, s * 0.0085, 0.0135)], [0.0050, 0.0058, 0.0030], 0.0030, 8)
        ell(at(0.0165, s * 0.0150, 0.0100), (0.0058, 0.0040, 0.0036), 0.0010, op='sub')
        ell(at(0.0050, s * 0.0175, -0.0060), (0.0120, 0.0075, 0.0100), 0.0040)
        path([at(-0.006, s * 0.0130, 0.0170), at(-0.018, s * 0.0185, 0.0290), at(-0.029, s * 0.0200, 0.0370)], [0.0088, 0.0066, 0.0008], 0.0030, 40, flat=(tuple(fwd * 0.6 - up * 0.8), 0.50))
        path([at(-0.006, s * 0.0170, 0.0235), at(-0.019, s * 0.0220, 0.0330)], [0.0036, 0.0010], 0.0010, 30, op='sub')
    return at


def drake(g, o, fwd, side, up, k=1.0, garde=0.0):
    """Sculpte une tête de dragon de proue : gueule ouverte, nez et menton en volute, gros œil cerné, crinière en
    boucles (mêmes réglages que loup ; 7 cm de la nuque au nez à l'échelle 1)."""
    o, fwd, side, up = (np.asarray(v, float) for v in (o, fwd, side, up))
    at = lambda f, s, h: tuple(o + k * (fwd * f + side * s + up * h))
    plat = lambda part: (tuple(side), part)
    path = lambda pts, rr, bl, n, **kw: g.path(pts, [r * k for r in rr], bl * k, n, **kw)
    ell = lambda c, r, bl, **kw: g.ell(c, tuple(np.abs(fwd) * r[0] * k + np.abs(side) * r[1] * k + np.abs(up) * r[2] * k), bl * k, **kw)
    boucle = lambda c, r, a0, a1, n=30: [at(c[0] + r(t) * math.cos(math.radians(a0 + (a1 - a0) * t)), 0, c[1] + r(t) * math.sin(math.radians(a0 + (a1 - a0) * t))) for t in np.linspace(0, 1, 9)]
    if garde:
        path([at(0, 0, -0.002), at(-garde, 0, -0.004)], [0.0160, 0.0165], 0.005, 12, flat=plat(0.92))
    path([at(-0.008, 0, 0.000), at(0.004, 0, 0.0020), at(0.016, 0, 0.0030)], [0.0168, 0.0162, 0.0120], 0.005, 14, flat=plat(0.90))
    # le haut de la gueule : un pont creusé, puis le nez qui s'enroule vers l'arrière
    path([at(0.012, 0, 0.0050), at(0.028, 0, 0.0016), at(0.043, 0, 0.0024), at(0.0530, 0, 0.0068)], [0.0112, 0.0088, 0.0078, 0.0066], 0.0040, 24, flat=plat(0.92))
    path(boucle((0.0490, 0.0150), lambda t: 0.0092 - 0.0052 * t, -62, 250), [0.0064, 0.0060, 0.0054, 0.0048, 0.0042, 0.0037, 0.0033, 0.0030, 0.0030], 0.0009, 34, flat=plat(0.98))
    # le bas : une mâchoire mince, un menton qui s'enroule vers le bas
    path([at(0.004, 0, -0.0130), at(0.022, 0, -0.0180), at(0.038, 0, -0.0190), at(0.0460, 0, -0.0186)], [0.0086, 0.0062, 0.0050, 0.0046], 0.0030, 24, flat=plat(0.90))
    path(boucle((0.0450, -0.0245), lambda t: 0.0064 - 0.0034 * t, 88, -210), [0.0046, 0.0042, 0.0038, 0.0033, 0.0029, 0.0026, 0.0024, 0.0022, 0.0022], 0.0007, 30, flat=plat(0.98))
    for s in (-1, 1):
        path([at(0.0010, s * 0.0118, 0.0112), at(0.0090, s * 0.0132, 0.0150), at(0.0180, s * 0.0118, 0.0128), at(0.0235, s * 0.0086, 0.0068)], [0.0024, 0.0034, 0.0032, 0.0012], 0.0014, 22)
        ell(at(0.0116, s * 0.0116, 0.0076), (0.0068, 0.0044, 0.0050), 0.0007)
        path([at(0.0185, s * 0.0086, -0.0040), at(0.032, s * 0.0086, -0.0058), at(0.046, s * 0.0076, -0.0036)], [0.0012, 0.0021, 0.0014], 0.0010, 16)
        # une oreille en feuille, plaquée vers l'arrière, et une boucle de crinière dessous
        path([at(-0.002, s * 0.0110, 0.0100), at(-0.013, s * 0.0158, 0.0170), at(-0.025, s * 0.0170, 0.0190), at(-0.0350, s * 0.0150, 0.0150)], [0.0050, 0.0056, 0.0042, 0.0005], 0.0020, 26, flat=plat(0.50))
        path([at(0.0020, s * 0.0130, -0.0060), at(-0.008, s * 0.0166, -0.0040), at(-0.018, s * 0.0170, -0.0060), at(-0.0200, s * 0.0162, -0.0120), at(-0.0150, s * 0.0160, -0.0130)], [0.0044, 0.0038, 0.0032, 0.0026, 0.0018], 0.0012, 30, flat=plat(0.62))
    return at


def sculpte(t, low=(112, 80, 52), high=(154, 114, 76), seed=0, axis=2, wax=0.5):
    """Bois taillé au couteau : grain fin, creux noircis, arêtes polies par les mains."""
    c, h = M.timber(t, low, high, seed, axis=axis, rings=250, crack=0.12)
    c = L.mix(c, np.asarray(low, F) * 0.36, np.clip(L.step(-40, -340, t.C1) * 0.72 + L.step(0.80, 0.30, t.O) * 0.62, 0, 0.90))
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.30 + 10, 255), np.clip(L.step(120, 640, t.C1) * 0.50 + t.E * 0.30, 0, 0.7))
    return c * (1 - 0.10 * wax * np.clip(bruit(t, 14, 3, seed + 8) + 0.3, 0, 1))[:, None], h


def epicea(t, low=(168, 124, 74), high=(214, 176, 118), seed=0, across=0, pace=0.0021):
    """Bois de table d'harmonie : deux planches jointes, des lignes fines et droites, plus serrées au milieu."""
    u = t.P[:, across] + 0.0011 * bruit(t, 5, 2, seed)
    k = np.abs(u) / pace
    k = np.where(k < 14, k, 14 + (k - 14) * 0.62)
    f, n = k % 1, np.floor(k) * np.where(u < 0, -1, 1)
    tone = L.gnoise(np.stack([n * 1.37, 0 * n + seed, t.P[:, 2] * 1.6], 1).astype(F), seed + 1)
    ligne = L.step(0.35, 0.86, f) * L.step(1.0, 0.93, f)
    soie = np.clip(bruit(t, 420, 1, seed + 2), 0, 1) * L.step(0.1, 0.5, bruit(t, 18, 2, seed + 3))
    c = L.mix(high, low, np.clip(0.60 * ligne + 0.30 * tone + 0.10, 0, 1))
    c = c * (1 + 0.10 * soie + 0.09 * bruit(t, 7, 3, seed + 4))[:, None]
    c = L.mix(c, np.asarray(low, F) * 0.55, L.step(0.0009, 0.0004, np.abs(u)) * 0.7)
    return c * (1 - 0.35 * t.D)[:, None], 0 * u


def pelage(g, at, k, side, tufts, back=()):
    """Les mèches d'une collerette : tufts = [(f, h, s, longueur, vers où en f, vers où en h)…], des deux côtés ; back : [(f, h, vers f, vers h, longueur)…] au milieu."""
    side = np.asarray(side, float)
    for s in (-1, 1):
        for f, h, w, ln, df, dh in tufts:
            g.path([at(f, s * w, h), at(f + df * ln * 0.6, s * (w + 0.0030), h + dh * ln * 0.6), at(f + df * ln, s * (w + 0.0010), h + dh * ln)], [0.0056 * k, 0.0036 * k, 0.0003 * k], 0.0014 * k, 20, flat=(tuple(side), 0.60))
    for f, h, df, dh, ln in back:
        g.path([at(f, 0, h), at(f + df * ln * 0.55, 0, h + dh * ln * 0.55), at(f + df * ln, 0, h + dh * ln)], [0.0056 * k, 0.0036 * k, 0.0003 * k], 0.0014 * k, 20)


def pelage_fer(t, truffe=None, low=(44, 47, 55), high=(102, 108, 120), seed=7, fx=(900, 900, 70)):
    """Fer sculpté en poil : creux noirs, mèches claires ; truffe : (deux points, rayon)."""
    c, h = fer(t, low, high, seed, rust=0.0, hammer=0.0)
    poil = strie(t, *fx, seed + 1)
    c = c * (1 + 0.16 * poil)[:, None]
    c = L.mix(c, (22, 24, 30), np.clip(L.step(-60, -500, t.C1) * 0.7 + (1 - t.O) * 0.45, 0, 0.85))
    if truffe is not None:
        c = L.mix(c, (20, 21, 26), L.step(truffe[1] * 1.24, truffe[1], L.seg_dist(t.P, np.array(truffe[0]))[0]) * 0.8)
    return L.mix(c, np.minimum(np.asarray(high, F) * 1.62 + 12, 255), L.step(500, 1900, t.C1) * 0.30), h * 0.5 + 0.00006 * poil


def col_de_poil(bag, mat, rayon, y0, y1, rangs=4, n=24, long=0.042, wide=0.0082, out=0.012, plat=1.0, seed=7, axes=None):
    """Un col de fourrure autour d'un tube : un bourrelet, puis des rangs de mèches fines qui retombent. rayon(y) ; axes : (x, y, z) du tube."""
    X_, Y_, Z_ = np.eye(3) if axes is None else np.asarray(axes, float)
    rnd = np.random.default_rng(seed)
    ys = np.linspace(y0, y1, 5)
    rr = np.array([float(rayon(y)) for y in ys]) + np.array([0.0015, 0.55, 0.75, 0.80, 0.35]) * out
    J.section(bag, mat, [tuple(Y_ * y) for y in ys[::-1]], rr[::-1], rr[::-1] * plat, Z_, 18)
    for q in range(rangs):
        y = y0 + (y1 - y0) * (q + 1.0) / rangs
        for k in range(n):
            a = math.tau * (k + 0.5 * (q % 2) + rnd.uniform(-0.22, 0.22)) / n
            u = X_ * math.cos(a) + Z_ * math.sin(a) * plat
            v = (-X_ * math.sin(a) + Z_ * math.cos(a)) * rnd.uniform(-0.30, 0.30)
            lg, w = long * rnd.uniform(0.80, 1.22), wide * rnd.uniform(0.75, 1.20)
            foot = u * (float(rayon(y)) + out * 0.30) + Y_ * y
            lift = out * rnd.uniform(0.75, 1.25)
            J.section(bag, mat, [tuple(foot), tuple(foot + u * lift - Y_ * lg * 0.45 + v * lg * 0.5), tuple(foot + u * lift * 0.55 - Y_ * lg + v * lg * 1.25)],
                      np.array([w * 0.75, w, w * 0.06]), np.array([w * 0.40, w * 0.48, w * 0.05]), tuple(L.unit(u)), 4)


def poil(t, low=(52, 50, 50), high=(132, 126, 118), clair=(176, 168, 154), long=0.042, seed=0, fin=520.0):
    """Du poil peint dans le sens des mèches (t.S le long, t.V autour) : racines sombres, jarres claires, pointes brunies."""
    g = np.floor(bruit(t, 9, 1, seed + 4) * 3)
    q = L.gnoise(np.stack([t.V * fin, t.S * 24, g], 1).astype(F), seed + 1)
    q2 = L.gnoise(np.stack([t.V * fin * 2.3, t.S * 40, g + 7], 1).astype(F), seed + 2)
    c = L.mix(low, high, np.clip(0.42 + 0.62 * q + 0.35 * q2 + 0.25 * bruit(t, 22, 2, seed + 3), 0, 1))
    c = L.mix(c, clair, np.clip(L.step(0.12, 0.55, q2 + 0.4 * q), 0, 1) * 0.65)
    c = L.mix(c, np.asarray(low, F) * 0.62, L.step(0.72, 1.05, t.S / long) * 0.55 + np.clip((1 - t.O) * 0.5, 0, 0.5))
    return c, 0.00018 * (q + q2)


def volume(lo, hi, step):
    """Un volume à sculpter, de lo à hi."""
    return L.Field(*(np.arange(a, b + step, step) for a, b in zip(lo, hi)))


# --- Ce qui peint ------------------------------------------------------------------------
# Chaque recette rend (couleurs 0-255, relief en mètres).

ACIER = ((96, 101, 110), (190, 197, 206))
SOMBRE = ((52, 55, 62), (112, 118, 128))
ARGENT = ((150, 152, 156), (232, 232, 226))
OR = ((158, 112, 44), (244, 204, 118))
LAITON = ((112, 78, 34), (226, 182, 98))
CUIVRE = ((104, 58, 38), (206, 132, 88))
BRONZE = ((92, 64, 36), (190, 146, 84))
BLEUI = ((23, 32, 58), (60, 79, 120))
OS = ((150, 128, 94), (224, 212, 184))


def bruit(t, freq, octaves=3, seed=0):
    return Mt.noise(t, freq, octaves, seed)


def strie(t, fx, fy, fz, seed=0):
    """Bruit étiré : fx, fy, fz taches par mètre."""
    return L.pmap(lambda p: L.gnoise(p, seed), (t.P * np.array([fx, fy, fz], F)).astype(F))


def acier(t, low=ACIER[0], high=ACIER[1], seed=0, rust=0.03, stain=(92, 66, 48), meule='x', nicks=0.5, bright=1.0):
    """Acier de lame : nuances larges, traces de meule en travers, quelques taches, fil poli, petites brèches."""
    a, b = bruit(t, 9, 3, seed + 1), bruit(t, 34, 3, seed + 2)
    g = strie(t, 20, 60, 760, seed + 3) if meule == 'x' else strie(t, 760, 760, 20, seed + 3)
    g = g * t.fine(0.0013)
    c = L.mix(low, high, np.clip(0.52 + 0.34 * a + 0.12 * b + 0.13 * g, 0, 1))
    s = L.step(0.62, 0.86, strie(t, 150, 90, 30, seed + 4)) * 0.4                    # rayures en biais
    c = L.mix(c, np.minimum(c * 1.30 + 10, 255), s)
    r = L.step(0.52 - rust * 0.7, 0.78 - rust * 0.6, 0.5 + 0.6 * b + 0.45 * a) * L.step(1.0, 0.3, t.E) * min(rust * 14, 1.0)
    speck = L.step(0.1, 0.6, bruit(t, 210, 2, seed + 5)) * t.fine(0.0016)
    c = L.mix(c, stain, r * (0.22 + 0.4 * speck))
    c = L.mix(c, np.minimum(np.asarray(high, F) * (1.10 + 0.10 * bright) + 14, 255), np.clip(t.E * 0.85, 0, 1))
    c = c * (1 - 0.35 * t.D)[:, None]
    return c, 0.00006 * g - 0.0002 * r * speck


def corroye(t, x, d, half, core=0.46, rods=2, twist=0.030, low=(66, 71, 80), high=(182, 189, 198), seed=0, edge=ACIER, run=6.0):
    """Acier corroyé : deux ou trois barres tordues au milieu (torsades et stries droites en alternance), des
    tranchants d'acier fin. x : écart à l'axe ; d : distance le long de la lame ; half : demi-largeur ici."""
    n, m = bruit(t, 30, 3, seed + 1), bruit(t, 90, 2, seed + 2)
    c, h = acier(t, *edge, seed=seed + 3, rust=0.0)
    q = x / (core * np.maximum(half, 1e-4))
    row = np.clip(np.floor((q + 1) / 2 * rods), 0, rods - 1)
    y = (q + 1) / 2 * rods - row - 0.5
    way = np.where(row % 2 == 0, 1.0, -1.0)
    turn = L.step(0.30, 0.70, 0.5 + 0.5 * np.sin(math.tau * d / (twist * run) + row * math.pi + 0.8 * n))
    biais = np.sin(math.tau * (d / (twist * 0.36) + way * (y + 0.6 * y ** 3) * 1.9) + 1.3 * n + 0.6 * m)
    droit = np.sin(math.tau * (y * 4.2 + 0.28 * n) + 1.2 * np.sin(d * 60 + row))
    p = droit + (biais - droit) * turn
    p = L.step(-0.55, 0.55, p + 0.35 * m)
    inner = L.mix(low, high, np.clip(p * 0.92 + 0.05 + 0.06 * n, 0, 1))
    joint = L.step(0.055, 0.0, np.abs(np.abs(y) - 0.5)) * (np.abs(q) < 0.98)
    inner = inner * (1 - 0.40 * joint)[:, None]
    on = L.step(1.05, 0.97, np.abs(q) + 0.05 * n)
    line = np.exp(-(((np.abs(q) - 1.05 + 0.05 * n) / 0.05) ** 2))
    c = L.mix(c, inner, on)
    c = L.mix(c, (232, 236, 238), line * 0.35)                                       # la trempe, une ligne claire
    return c, h + 0.00012 * p * on


def graver(t, c, h, mask, dark=(30, 28, 30), depth=0.0005, amount=0.85):
    """Creuse le motif, noirci au fond."""
    return L.mix(c, dark, np.clip(mask, 0, 1) * amount), h - depth * mask


def incruster(t, c, h, mask, metal=ARGENT, seed=0, shade=None, worn=0.25, raise_=0.00025):
    """Fil d'argent, d'or ou de cuivre battu dans une gorge : un bord sombre, un dessus poli, des manques."""
    n = bruit(t, 70, 3, seed + 41)
    if shade is not None:
        c = c * (1 - 0.60 * np.clip(shade - mask, 0, 1))[:, None]
    lost = L.step(0.36, 0.60, n + worn - 0.25) if worn else 0 * n
    g = L.mix(metal[0], metal[1], np.clip(0.62 + 0.55 * n + 0.10 * bruit(t, 240, 2, seed + 42), 0, 1))
    on = np.clip(mask, 0, 1)
    c = L.mix(c, np.asarray((26, 24, 26), F) * np.ones((len(t), 1), F), on * lost * 0.8)
    return L.mix(c, g, on * (1 - lost)), h + raise_ * on * (1 - lost) - 0.0003 * on * lost


def poli(t, low=LAITON[0], high=LAITON[1], seed=0, tarnish=(58, 42, 26), amount=0.35, hammer=0.0):
    """Laiton, bronze doré, argent : poli sur les arêtes, mat et sombre au fond."""
    a, b = bruit(t, 16, 3, seed + 1), bruit(t, 62, 3, seed + 2)
    c = L.mix(low, high, np.clip(0.55 + 0.34 * a + 0.18 * b + 0.22 * t.U, 0, 1))
    dull = np.clip(L.step(0.75 - amount, 1.15 - amount, 0.62 + 0.5 * b + 0.3 * a) * 0.55 + (1 - t.O) * 0.9 * amount + t.D * 0.6, 0, 0.9) * (1 - 0.8 * t.E)
    dull = np.clip(dull + L.step(-10, -120, t.C1) * 0.5, 0, 0.9)
    c = L.mix(c, tarnish, dull)
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.16 + 16, 255), np.clip(t.E * 0.75 + L.step(60, 320, t.C1) * 0.6, 0, 0.9))
    h = 0 * a
    if hammer:
        d, _, k = L.pmap(lambda p: L.cells(p, 120, seed + 3), t.P)
        dent = L.step(0.75, 0.05, d)
        h = h - 0.0005 * hammer * dent
        c = c * (1 + 0.14 * hammer * (k - 0.5))[:, None]
    return c, h


def fer(t, low=(58, 60, 66), high=(126, 130, 138), seed=0, rust=0.22, hammer=1.0, stain=(104, 64, 42)):
    """Fer forgé, noir de forge, martelé, un peu rouillé dans les creux, usé aux arêtes."""
    a, b = bruit(t, 13, 3, seed + 1), bruit(t, 55, 3, seed + 2)
    d, _, k = L.pmap(lambda p: L.cells(p, 88, seed + 3), t.P)
    dent = L.step(0.80, 0.05, d) * hammer
    c = L.mix(low, high, np.clip(0.42 + 0.38 * a + 0.16 * b + 0.12 * (k - 0.5) * hammer + 0.16 * t.U, 0, 1))
    r = np.clip(L.step(0.62 - rust, 0.95 - rust, 0.5 + 0.5 * b + 0.4 * a) + 0.5 * t.D * rust + (1 - t.O) * rust, 0, 1)
    speck = 0.7 + 0.5 * bruit(t, 190, 2, seed + 4)
    c = L.mix(c, np.asarray(stain, F) * speck[:, None], r * 0.55 * (1 - t.E))
    c = L.mix(c, np.minimum(np.asarray(high, F) * 1.45 + 14, 255), np.clip(t.E * 0.72 + L.step(70, 380, t.C1) * 0.65, 0, 0.9))
    c = c * (1 - 0.30 * t.D)[:, None]
    return c, -0.0006 * dent + 0.00025 * b * r


def vert(t, low=BRONZE[0], high=BRONZE[1], seed=0, amount=0.5, green=((42, 76, 70), (110, 148, 130)), sea=True):
    """Bronze resté dans la mer : vert-de-gris au creux et en plaques, métal nu où la main et le fil frottent."""
    a, b = bruit(t, 15, 4, seed + 1), bruit(t, 58, 3, seed + 2)
    c, h = poli(t, low, high, seed, tarnish=(52, 36, 24), amount=0.42)
    on = L.step(0.66 - amount * 0.55, 0.86 - amount * 0.5, 0.52 + 0.55 * a + 0.20 * b + 0.45 * (1 - t.O) + 0.30 * t.D - 0.55 * t.E - np.clip(t.C1, -150, 260) * 0.0016)
    g = L.mix(green[0], green[1], np.clip(0.45 + 0.6 * b + 0.35 * bruit(t, 170, 2, seed + 3), 0, 1))
    c = L.mix(c, g, on * 0.90)
    run = np.exp(-(((on - 0.5) / 0.22) ** 2))
    c = L.mix(c, (60, 44, 32), run * 0.42)
    return c, h + 0.0005 * on * (0.6 + 0.5 * b)


def os_(t, low=OS[0], high=OS[1], seed=0, axis=2, pores=1.0, stain=(112, 84, 52), wear=1.0):
    """Os de baleine : fibres et petits pores dans la longueur, jauni au creux, poli par la main."""
    a, b = bruit(t, 11, 3, seed + 1), bruit(t, 46, 3, seed + 2)
    f = np.full(3, 420.0)
    f[axis] = 42.0
    g = L.pmap(lambda p: L.gnoise(p, seed + 3), (t.P * f.astype(F)).astype(F))
    f[:] = 900.0
    f[axis] = 150.0
    q = L.pmap(lambda p: L.gnoise(p, seed + 4), (t.P * f.astype(F)).astype(F)) * t.fine(0.0012)
    pore = L.step(0.36, 0.62, q + 0.25 * b) * pores
    c = L.mix(low, high, np.clip(0.60 + 0.35 * a + 0.16 * g + 0.10 * b + np.clip(t.C1, -120, 120) * 0.0022, 0, 1))
    c = L.mix(c, stain, np.clip(L.step(0.25, 0.75, 0.40 + 0.6 * b - 0.3 * a) * 0.30 + (1 - t.O) * 0.75 + 0.45 * t.D, 0, 0.8))
    c = c * (1 - 0.42 * pore)[:, None]
    c = L.mix(c, (240, 232, 210), np.clip(t.E * 0.55 + L.step(60, 300, t.C1) * 0.35, 0, 0.7) * wear)
    return c, 0.00018 * g - 0.0005 * pore


def corne(t, tip=(38, 30, 28), body=(132, 96, 60), glow=(204, 164, 104), seed=0, axis=2, at=None):
    """Corne polie : couches dans la longueur, ambre par endroits ; at : part sombre (0 à 1) de chaque point."""
    f = np.full(3, 260.0)
    f[axis] = 14.0
    g = L.pmap(lambda p: L.fbm(p, 1.0, 3, seed + 1), (t.P * f.astype(F)).astype(F))
    a = bruit(t, 18, 3, seed + 2)
    k = np.clip(0.5 + 0.55 * a + 0.35 * g, 0, 1)
    c = L.mix(body, glow, L.step(0.45, 0.95, k))
    c = L.mix(c, tip, np.clip(L.step(0.50, 0.05, k) * 0.75 + (0 if at is None else at), 0, 1))
    return L.mix(c, np.minimum(c * 1.4 + 22, 255), np.clip(t.E * 0.4, 0, 1)), 0.00012 * g


def frene(t, low=(104, 78, 52), high=(188, 154, 108), seed=0, axis=2, rings=95, crack=0.35, wax=0.0):
    """Bois de hampe : veines dans la longueur, arêtes claires, crasse où l'on serre."""
    c, h = M.timber(t, low, high, seed, axis=axis, rings=rings, crack=crack)
    c = c * (1 + 0.10 * bruit(t, 9, 3, seed + 9))[:, None]
    c = L.mix(c, np.minimum(c * 1.28 + 14, 255), t.E * 0.55)
    if wax:
        c = L.mix(c, c * 0.72, L.step(0.1, 0.6, bruit(t, 7, 3, seed + 8)) * wax)
    return c * (1 - 0.35 * t.D)[:, None], h


def cuir(t, low=(44, 50, 62), high=(92, 104, 122), seed=0, wide=0.0, thread=(170, 150, 112), edge=None, stitch=0.0):
    """Cuir : grain, plis, bords usés plus clairs."""
    c, h = Mt.leather(t, low, high, wide, stitch, thread, seed, edge if edge is not None else tuple(np.minimum(np.asarray(high) * 1.35, 255)))
    return L.mix(c, np.minimum(np.asarray(high, F) * 1.35 + 8, 255), t.E * 0.5), h


def torons(t, low=(92, 74, 50), high=(188, 162, 118), pitch=0.005, lay=0.0062, seed=0, metal=False):
    """Les brins d'une ficelle enroulée serré (fil) : S suit le manche, V le tour."""
    k = np.floor(t.S / pitch)
    y = t.S / pitch - k
    n = bruit(t, 120, 2, seed + 1)
    a = np.sin(math.tau * (t.V / lay + y * 0.9 + k * 0.37) + 0.5 * n)
    round_ = np.sqrt(np.clip(1 - (2 * y - 1) ** 2, 0, 1))
    tone = L.gnoise(np.stack([k * 1.7, 0 * k, 0 * k], 1).astype(F), seed + 2)
    c = L.mix(low, high, np.clip(0.34 + 0.34 * a + 0.34 * round_ + 0.22 * tone + 0.16 * n, 0, 1))
    c = c * (0.42 + 0.58 * round_)[:, None]
    if metal:
        c = L.mix(c, np.minimum(np.asarray(high, F) * 1.25, 255), L.step(0.5, 1.0, a) * round_ * 0.5)
    return c, 0.0005 * round_ + 0.00022 * a


def galuchat(t, low=(66, 78, 80), high=(168, 182, 172), size=0.0030, seed=0):
    """Peau de raie ou de requin : petites perles serrées, polies au sommet."""
    d1, d2, k = L.pmap(lambda p: L.cells(p, 1 / size, seed), t.P)
    bead = L.step(0.04, 0.30, d2 - d1)
    a = bruit(t, 20, 3, seed + 1)
    c = L.mix(low, high, np.clip(bead * (0.55 + 0.35 * k) + 0.22 * a, 0, 1))
    return c, 0.0004 * bead


def frange(t, low=(84, 16, 22), high=(176, 44, 44), seed=0, tip=None):
    """Fils de laine ou crins qui pendent le long de z."""
    a = np.arctan2(t.P[:, 1], t.P[:, 0])
    g = L.gnoise(np.stack([np.cos(a) * 60, np.sin(a) * 60, t.P[:, 2] * 9], 1).astype(F), seed) + 0.6 * L.gnoise(np.stack([np.cos(a) * 160, np.sin(a) * 160, t.P[:, 2] * 14], 1).astype(F), seed + 1)
    c = L.mix(low, high, np.clip(0.48 + 0.75 * g + 0.10 * bruit(t, 20, 2, seed + 2), 0, 1))
    if tip is not None:
        c = L.mix(c, tip[2], L.step(tip[0], tip[1], t.P[:, 2]) * np.clip(0.75 + 0.5 * g, 0, 1))
    return c, 0.0009 * g


def tresse_ronde(t, r, wide, m=3, half=0.0042):
    """Tresse en rond autour d'un manche de rayon r : part de brin (0 à 1) et ombre, sur wide mètres le long de z."""
    a = np.arctan2(t.P[:, 1], t.P[:, 0]) * r
    turn = math.tau * r / m
    best, tone = np.full(len(t), -9.0, F), np.zeros(len(t), F)
    for s in (-1, 1):
        d = np.abs(np.mod(a - s * t.P[:, 2] * turn / wide + turn / 2, turn) - turn / 2) * 0.80
        up = s * np.sign(np.sin(math.tau * t.P[:, 2] / wide + 1e-3))
        on = d < half
        win = on & (up > best)
        tone = np.where(win, 1 - (d / half) ** 2, tone)
        best = np.where(win, up, best)
    return (best > -5).astype(F), tone


def bleui(t, seed=0):
    """Acier bleui au feu."""
    return L.mix(L.mix(BLEUI[0], BLEUI[1], np.clip(0.5 + 0.45 * bruit(t, 20, 3, seed + 6) + 0.12 * bruit(t, 70, 2, seed + 7), 0, 1)), (186, 194, 208), np.clip(t.E * 0.75, 0, 1))


def rouille(t, low=(44, 42, 44), high=(104, 100, 100), seed=0, amount=0.45, stain=((52, 34, 28), (124, 80, 56)), salt=0.22):
    """Fer resté dans la mer : croûtes, coulures brunes, sel au creux, métal nu sur les arêtes."""
    a, b, g = bruit(t, 11, 4, seed + 1), bruit(t, 46, 3, seed + 2), bruit(t, 190, 2, seed + 4)
    d, d2, k = L.pmap(lambda p: L.cells(p, 95, seed + 3), t.P + 0.004 * np.stack([b, a, g], 1))
    ecaille = L.step(0.0, 0.16, d2 - d) * (0.6 + 0.4 * (k > 0.35))
    c = L.mix(low, high, np.clip(0.42 + 0.38 * a + 0.25 * b + 0.12 * g, 0, 1))
    r = np.clip(L.step(0.72 - amount * 0.6, 0.98 - amount * 0.5, 0.5 + 0.55 * a + 0.35 * b + 0.35 * t.D), 0, 1)
    c = L.mix(c, L.mix(stain[0], stain[1], np.clip(0.42 + 0.55 * b + 0.45 * g, 0, 1)), r * 0.82)
    c = c * (0.86 + 0.14 * ecaille)[:, None]
    c = L.mix(c, (168, 166, 156), np.clip((1 - t.O) * 1.1 + t.D * 0.4, 0, 1) * salt * (0.6 + 0.5 * g))
    c = L.mix(c, (156, 152, 152), np.clip(t.E * 0.5 + L.step(80, 420, t.C1) * 0.35, 0, 0.8) * (1 - 0.6 * r))
    return c, 0.0005 * ecaille + 0.0007 * b + 0.0003 * g


def verre(t, at, way, r, deep=(58, 6, 16), light=(168, 22, 34), seed=0, shine=(255, 224, 214)):
    """Pierre taillée en goutte : profonde au milieu du bord, claire au cœur, un éclat vers le haut."""
    w = L.unit(np.asarray(way, float))
    q = t.P - np.asarray(at, F)
    side = np.linalg.norm(q - (q @ w.astype(F))[:, None] * w.astype(F), axis=1) / r
    c = L.mix(light, deep, np.clip(side * 1.05 + 0.25 * bruit(t, 60, 2, seed), 0, 1))
    a, u, v = O.basis(w)
    spot = np.exp(-(((q @ u.astype(F)) / r - 0.30) ** 2 + ((q @ v.astype(F)) / r + 0.30) ** 2) / 0.030)
    return L.mix(c, shine, np.clip(spot, 0, 0.9)), 0 * side


# --- Les photos, puis la sortie ----------------------------------------------------------

def sortir(choices, argv):
    """python eNN_nom.py <dossier> [choix,…] [brouillon] : écrit NN-k.glb et NN-k.png, et NN-k.json (titre, texte)."""
    out = argv[1]
    wanted = [int(k) for k in argv[2].split(',')] if len(argv) > 2 and argv[2][0].isdigit() else sorted(choices['choix'])
    draft = 'brouillon' in argv
    os.makedirs(out, exist_ok=True)
    for k in wanted:
        t0 = time.time()
        one = choices['choix'][k]
        e = Etabli()
        one['fait'](e)
        path = os.path.join(out, '%s-%d' % (choices['numero'], k))
        e.finish(path, size=1024 if draft else one.get('image', choices.get('image', 2048)), samples=8 if draft else 16, quick=draft)
        with open(path + '.json', 'w', encoding='utf-8') as f:
            json.dump({'numero': choices['numero'], 'choix': k, 'element': choices['element'], 'titre': one['titre'], 'texte': one['texte'], 'piece': list(e.pieces)}, f, ensure_ascii=False, indent=1)
        print('=== %s.%d %s : %.0f s' % (choices['numero'], k, one['titre'], time.time() - t0), flush=True)
