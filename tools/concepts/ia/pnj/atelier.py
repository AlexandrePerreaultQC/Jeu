"""Atelier des PNJ 11 à 20 (propositions d'Opus) : chemins, qualité, assemblage des pièces.

Un personnage est rangé en pièces rigides, une par os du jeu (body_rig.gd), avec les mêmes noms,
les mêmes pivots et les mêmes tailles que les modèles actuels : toutes les animations du jeu
marchent telles quelles. Une pièce « …_d » sans « …_g » est recopiée en miroir par les photos.

    python <script>.py <copie du jeu> <dossier de sortie> <choix 1 à 3> [brouillon] [leger] [tete|corps|arme]

« leger » : la version rangée dans le jeu (gens.py), mêmes formes avec moins de triangles.
"""
import inspect
import json
import math
import os
import random
import sys
import time

GAME, DEST = sys.argv[1], sys.argv[2]
CHOICE = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 1
OPTIONS = sys.argv[4:]
DRAFT = 'brouillon' in OPTIONS
CLAY = 'argile' in OPTIONS       # aperçu de la seule sculpture (rapide), sans peinture
LEGER = 'leger' in OPTIONS
ONLY = [a for a in OPTIONS if a in ('tete', 'corps', 'arme')]
HERE = os.path.dirname(os.path.abspath(__file__))
IA = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(GAME, 'tools/blender'), IA, os.path.join(IA, 'troll')]

import numpy as np
from scipy.spatial import cKDTree

import forme
import opus_anatomie as A
import opus_atours as K
import opus_lib as L
import opus_matieres as M
import opus_peinture as T

F = np.float32
STEP = 1.35 if DRAFT else 1.0
QUALITY = dict(size=1024, samples=6) if DRAFT else dict(size=2048, samples=20)
START = time.time()
## Version du jeu : part des triangles gardée par les volumes sculptés, selon le début de leur nom (la
## première entrée qui va), et par les petites pièces des sacs (boucles, cordes, clous). Un visage
## garde presque tout, sinon les yeux se ferment.
PARTS = (('peau_tete', 0.68), ('tete', 0.68), ('poing', 0.55), ('', 0.42))
PETITES, ENTIERE = 0.52, 48      # part des petites pièces ; en dessous de ENTIERE triangles, une pièce reste telle quelle
ECART = 0.0045     # un point qui s'écarte de plus que ça de la forme entière, après l'allègement, est corrigé (m)
A_PART = 16.0      # l'envers des plaques, dans le dépliage : écarté de plus que la plus grande pièce (m)

# --- Articulations du jeu (body_parts.gd), côté droit, repère du modèle -----------
SHOULDER = np.array([0.305, 1.375, 0.0])
ELBOW = np.array([0.0, -0.265, 0.0])
HAND = np.array([0.0, -0.265, -0.03])   # la poignée, depuis le coude
HIP = np.array([0.115, 0.82, 0.0])
KNEE = np.array([0.0, -0.41, 0.0])
ANKLE = np.array([0.0, -0.335, 0.0])
SOLE = -0.412                            # la semelle, depuis le genou
WAIST = 0.93
NECK = np.array([0.0, 1.47, 0.01])


_LEGER = [1.0]


def regime(f):
    """Allège les petits accessoires de la suite (tubes, anneaux, clous, boules, sangles, boucles) :
    f fois leurs côtés et leurs tronçons ; les plus gros tubes gardent au moins six côtés."""
    _LEGER[0] = f


def _allege(module, name, **floors):
    full = getattr(module, name)
    form = inspect.signature(full)

    def light(*args, **more):
        f = _LEGER[0]
        if f >= 1:
            return full(*args, **more)
        b = form.bind(*args, **more)
        b.apply_defaults()
        r = b.arguments.get('radii', b.arguments.get('r', 0.0))
        big = float(np.max(r)) if r is not None else 0.0
        for key, floor in floors.items():
            v = b.arguments[key]
            if key == 'sides':
                floor = floor + (big > 0.006) + (big > 0.012)
            if isinstance(v, (int, np.integer)) and v > floor:
                b.arguments[key] = max(floor, int(round(v * f)))
        return full(*b.args, **b.kwargs)
    setattr(module, name, light)


def _boucle(full):
    """Boucle à huit coins pour le régime léger : trois fois moins de faces que la grande."""
    def light(bag, mat, at, normal, tangent, width, high, r=0.007, tongue=True):
        if _LEGER[0] >= 1:
            return full(bag, mat, at, normal, tangent, width, high, r, tongue)
        n, t = L.unit(normal), np.asarray(tangent, float)
        t = L.unit(t - n * (t @ n))
        b = np.cross(n, t)
        at = np.asarray(at, float)
        x, y = width / 2, high / 2
        c = 0.26 * min(x, y)
        pts = [at + t * u + b * v + n * r * 0.6 for u, v in ((x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y), (x - c, -y))]
        K.closed_tube(bag, mat, pts, r, 5, n)
        if tongue:
            L.tube(bag, mat, [at - t * x + n * r * 1.2, at + n * r * 2.2, at + t * width * 0.60 + n * r * 0.9], [r * 0.85, r * 0.8, r * 0.45], 5, n=4)
    return light


def _clou(full):
    """Petit clou de quatre anneaux de moins : à cette taille, seul son reflet se voit."""
    def light(bag, mat, at, normal, r, high=0.55, sides=8, rings=2, sink=0.25, base=1.25):
        if _LEGER[0] >= 1 or r > 0.0080:
            return full(bag, mat, at, normal, r, high, sides, rings, sink, base)
        n = L.unit(normal)
        u = L.unit(np.cross(n, [0.31, 0.2, 0.93]))
        w = np.cross(n, u)
        sides = max(5, int(round(sides * _LEGER[0])))
        a = np.arange(sides) / sides * math.tau
        prof = [(0.08, high), (0.78, high * 0.58), (base * 0.92, -sink * 0.4)]
        P = np.array([np.asarray(at) + r * (h * n + q * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w)) for q, h in prof])
        bag.grid(mat, P, np.array([0.0, 0.5, 1.0]) * r * 2, np.linspace(0, 1, sides + 1) * r * 5, closed=True, caps=False)
    return light


_allege(L, 'tube', sides=4, n=4)
_allege(K, 'closed_tube', sides=4)
_allege(K, 'dome', sides=5)
_allege(K, 'ball', rows=5, sides=7)
_allege(K, 'strap', n=14)
_allege(K, 'coil', sides=4)
K.dome = _clou(K.dome)
K.buckle = _boucle(K.buckle)


def say(*words):
    print('[%4.0f s]' % (time.time() - START), *words, flush=True)


def _objet(self, name, mat, tris, weight=None, factor=0.003, keep_largest=True, detail=None, tidy=True, cache=None):
    """Field.object pour la version du jeu : pyfqmr replie bien moins de faces que Blender à ce compte.
    weight : là où il est petit, la maille reste plus serrée, comme dans la version entière."""
    import pyfqmr
    v, q = self.mesh()
    if keep_largest:
        v, q = L.largest(v, q)
    if cache is not None:
        q = q[~np.asarray(cache(v), bool)[q].all(1)]
        used = np.unique(q)
        new = np.zeros(len(v), q.dtype)
        new[used] = np.arange(len(used))
        v, q = v[used], new[q]
    share = next(part for start, part in PARTS if name.startswith(start))
    goal = int(max(min(tris, 120), tris * share))
    faces = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]).astype(np.int32)
    dense = np.asarray(v, float)
    small = pyfqmr.Simplify()
    small.setMesh(dense, faces)
    small.simplify_mesh(target_count=goal, aggressiveness=4, preserve_border=cache is not None, verbose=False)
    v, t, _ = small.getMesh()
    away, near = cKDTree(dense).query(v)      # un sommet sorti de la forme (une languette au bord d'une plaque) y revient
    if (away > ECART).any():
        say('%s : %d sommet(s) sortis de la forme, jusqu\'à %.0f mm, ramenés' % (name, (away > ECART).sum(), away.max() * 1000))
        v = np.where((away > ECART)[:, None], dense[near], v)
    ob = L.raw_object(name, v, np.asarray(t, np.int32), mat)
    if tidy:
        L.unfold(ob, self, 8, relax=4)
    L.own_normals(ob, self)
    L.FIELDS[ob.name] = detail or self
    return ob


def _avant(me):
    """Un sac tel qu'avant l'allègement, pour la peinture. Elle interpole entre les sommets la distance
    au bord d'une plaque (Texels.G) et les coordonnées des motifs (S, V) ; l'allègement retire les
    sommets du milieu, et un triangle dont les trois coins sont au bord deviendrait tout entier une arête
    usée, une tache pâle. On relit donc ces valeurs ici, point par point, sur la même pièce entière.
    Rend une fonction(objet, triangles, P, N, G, S)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    tv, tl, tp = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32), np.empty(n, np.int32)
    me.loop_triangles.foreach_get('vertices', tv)
    me.loop_triangles.foreach_get('loops', tl)
    me.loop_triangles.foreach_get('polygon_index', tp)
    tv, tl = tv.reshape(n, 3), tl.reshape(n, 3)
    co, grad, par = np.empty(len(me.vertices) * 3, F), np.empty(len(me.vertices), F), np.empty(len(me.loops) * 2, F)
    me.vertices.foreach_get('co', co)
    me.attributes['grad'].data.foreach_get('value', grad)
    me.uv_layers['param'].uv.foreach_get('vector', par)
    co, par = co.reshape(-1, 3), par.reshape(-1, 2)
    co = np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1)
    lot = np.empty(len(me.polygons), np.int32)
    me.attributes['morceau'].data.foreach_get('value', lot)
    lot = lot[tp]
    whole = {}
    for k in np.unique(lot):
        t = np.nonzero(lot == k)[0]
        used, corner = np.unique(tv[t], return_inverse=True)
        whole[int(k)] = (BVHTree.FromPolygons([Vector(p) for p in co[used]], corner.reshape(-1, 3).tolist()), co[tv[t]], np.concatenate([grad[tv[t]][..., None], par[tl[t]]], 2))

    def read(ob, tris, P, N, G, S):
        me = ob.data
        owner, lot = np.empty(len(me.loop_triangles), np.int32), np.empty(len(me.polygons), np.int32)
        me.loop_triangles.foreach_get('polygon_index', owner)
        me.attributes['morceau'].data.foreach_get('value', lot)
        lot = lot[owner[tris]]
        G, S = G.copy(), S.copy()
        for k, (tree, corners, values) in whole.items():
            m = np.nonzero(lot == k)[0]      # l'envers aussi : une face du dessus peut n'avoir gardé que des coins du dessous
            hits, spots = np.full(len(m), -1, np.int32), np.zeros((len(m), 3))
            for i, (p, w) in enumerate(zip(P[m].tolist(), N[m].tolist())):
                p, w = Vector(p), Vector(w)
                spot, way, index, _ = tree.ray_cast(p + w * 0.004, -w, 0.009)
                if index is None or way.dot(w) < 0.2:      # une corde coupe à travers une plaque courbe : elle est passée sous l'envers
                    near = [h for h in tree.find_nearest_range(p, 0.015) if h[1].dot(w) > 0.2]
                    if not near:
                        continue
                    spot, way, index, _ = min(near, key=lambda h: h[3])
                hits[i], spots[i] = index, spot
            ok = hits >= 0
            q, a = hits[ok], spots[ok] - corners[hits[ok], 0]
            e, f = corners[q, 1] - corners[q, 0], corners[q, 2] - corners[q, 0]
            ee, ef, ff, ae, af = ((u * v).sum(1) for u, v in ((e, e), (e, f), (f, f), (a, e), (a, f)))
            det = np.maximum(ee * ff - ef * ef, 1e-18)
            u, v = np.clip((ff * ae - ef * af) / det, 0, 1)[:, None], np.clip((ee * af - ef * ae) / det, 0, 1)[:, None]
            out = values[q, 0] * (1 - u - v) + values[q, 1] * u + values[q, 2] * v
            G[m[ok]], S[m[ok]] = out[:, 0], out[:, 1:]
        return G, S
    return read


def _deplier(me):
    """Dépliage d'un sac avant l'allègement : ses coordonnées (« param »), l'envers des plaques à part.
    L'allègement écrase leur tranche ; l'endroit et l'envers, qui ont les mêmes coordonnées, se
    retrouveraient sinon l'un sur l'autre dans l'image, en mosaïque."""
    n = len(me.loops)
    uv, corner, grad = np.empty(n * 2, F), np.empty(n, np.int32), np.empty(len(me.vertices), F)
    me.uv_layers['param'].uv.foreach_get('vector', uv)
    me.loops.foreach_get('vertex_index', corner)
    me.attributes['grad'].data.foreach_get('value', grad)
    start, total = (np.empty(len(me.polygons), np.int32) for _ in range(2))
    me.polygons.foreach_get('loop_start', start)
    me.polygons.foreach_get('loop_total', total)
    owner = np.empty(n, np.int32)
    order = np.argsort(start)
    owner[:] = np.repeat(order, total[order])
    back = np.bincount(owner, grad[corner] < 2.98, len(start)) == 0
    uv = uv.reshape(-1, 2)
    uv[back[owner], 0] += A_PART
    me.uv_layers.new(name='UVMap').uv.foreach_set('vector', uv.ravel())


def alleger(ob, share=PETITES, angle=50):
    """Garde cette part des triangles d'un sac de petites pièces. Les morceaux de moins de ENTIERE
    triangles (feuilles, plumes, clous, mèches) restent tels quels : une feuille allégée est un trou.
    Les yeux aussi : leur pupille est peinte sur leur quadrillage, et l'allégement la déchire."""
    import bmesh
    import bpy
    whole = bmesh.new()
    whole.from_mesh(ob.data)
    whole.faces.ensure_lookup_table()
    number = whole.faces.layers.int.new('morceau')
    seen, small, lots = set(), [], 0
    eyes = {k for k, m in enumerate(ob.data.materials) if 'oeil' in m.name}
    for f in whole.faces:
        if f in seen:
            continue
        seen.add(f)
        island, todo = [], [f]
        while todo:
            g = todo.pop()
            island.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h not in seen:
                        seen.add(h)
                        todo.append(h)
        if sum(len(g.verts) - 2 for g in island) < ENTIERE or island[0].material_index in eyes:
            small.extend(g.index for g in island)
        else:
            lots += 1
            for g in island:
                g[number] = lots
    count = len(whole.faces)
    if len(small) == count:
        whole.free()
        return ob
    part = whole.copy()                       # les gros morceaux, allégés à part
    part.faces.ensure_lookup_table()
    bmesh.ops.delete(part, geom=[part.faces[i] for i in small], context='FACES')
    rest = set(small)
    bmesh.ops.delete(whole, geom=[f for f in whole.faces if f.index not in rest], context='FACES')
    # Une nappe tournée finit sur un anneau de points confondus : sans les souder, l'allègement troue la pointe.
    bmesh.ops.remove_doubles(part, verts=part.verts, dist=1e-6)
    big = ob.copy()
    big.data = ob.data.copy()
    bpy.context.collection.objects.link(big)
    part.to_mesh(big.data)
    whole.to_mesh(ob.data)
    part.free()
    whole.free()
    for half in (big, ob):
        _deplier(half.data)
    T.AVANT[ob.name] = _avant(big.data)
    halves = _reduire(big, share)
    forme.only(ob)
    for half in halves:
        half.select_set(True)
    bpy.ops.object.join()
    return forme.soft(ob, angle)


def _reduire(big, share):
    """Allège un sac de gros morceaux numérotés. Ceux qui se déforment (un anneau de fil dont un triangle
    dépasse comme une languette) sont repris, moins allégés. Rend les objets à réunir."""
    import bmesh
    import bpy
    todo, out, first = None, [], big.data
    for part in (share, share * 1.45, min(share * 1.9, 0.95), 1.0):
        ob = big.copy()
        ob.data = first.copy()
        bpy.context.collection.objects.link(ob)
        if todo is not None:
            _garde(ob.data, todo)
        if part < 1.0:
            forme.only(ob)
            m = ob.modifiers.new('m', 'DECIMATE')
            m.ratio = part
            bpy.ops.object.modifier_apply(modifier='m')
            todo = _deformes(first, ob.data)
        else:
            todo = set()
        out.append(ob)
        if not todo:
            break
        lots = {v.value for v in ob.data.attributes['morceau'].data}
        _garde(ob.data, lots - todo)
        say('%s : %d morceau(x) déformé(s) à %.2f, repris' % (big.name, len(todo), part))
    bpy.data.objects.remove(big)
    return [ob for ob in out if len(ob.data.polygons)] or out[:1]


def _garde(me, lots):
    """Ne laisse dans une maille que ces morceaux."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    number = bm.faces.layers.int['morceau']
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[number] not in lots], context='FACES')
    bm.to_mesh(me)
    bm.free()


def _deformes(avant, apres):
    """Numéros des morceaux allégés dont un point s'écarte de plus de ECART de la pièce entière."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    def lire(me):
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        tri, face, lot, co = np.empty(n * 3, np.int32), np.empty(n, np.int32), np.empty(len(me.polygons), np.int32), np.empty(len(me.vertices) * 3, F)
        me.loop_triangles.foreach_get('vertices', tri)
        me.loop_triangles.foreach_get('polygon_index', face)
        me.attributes['morceau'].data.foreach_get('value', lot)
        me.vertices.foreach_get('co', co)
        return co.reshape(-1, 3), tri.reshape(-1, 3), lot[face]
    co, tri, lot = lire(avant)
    new, faces, owner = lire(apres)
    out = set()
    for k in np.unique(owner):
        used, corner = np.unique(tri[lot == k], return_inverse=True)
        tree = BVHTree.FromPolygons([Vector(p) for p in co[used]], corner.reshape(-1, 3).tolist())
        q = new[faces[owner == k]]                                 # (n, 3 coins, 3)
        spots = np.concatenate([q.mean(1), (q[:, 0] + q[:, 1]) / 2, (q[:, 1] + q[:, 2]) / 2, (q[:, 2] + q[:, 0]) / 2])
        size = float(np.ptp(co[used], 0).max())
        limit = max(min(ECART, 0.10 * size + 0.001), 0.015 * size)      # une cape n'a que de grandes mailles : leur diagonale change
        for p in spots:
            if tree.find_nearest(Vector(p))[3] > limit:
                out.add(int(k))
                break
    return out


if LEGER:
    L.Field.object = _objet


class Perso:
    """Les pièces d'un personnage, ses recettes et ses échantillons ; livrer() peint et range."""

    def __init__(self, name='corps'):
        self.name, self.pieces, self.recipes, self.swatches, self.shadows = name, {}, {}, {}, {}
        self.dense, self.zones = {}, {}
        self.caches, self.corsage, self.tout = [], None, None      # corsage : le haut du vêtement, maillé avec les manches (base.py)

    def put(self, piece, *obs):
        for ob in obs:
            self.pieces.setdefault(piece, []).extend(ob if isinstance(ob, (list, tuple)) else [ob])
        return self

    def bag(self, piece, bag, angle=50, fix=True):
        """Vide un Kitbag dans une pièce."""
        obs = bag.objects(piece, angle, fix)
        if LEGER and fix:      # sans fix : des nappes à deux faces, que l'allègement troue
            obs = [alleger(ob, angle=angle) for ob in obs]
        self.put(piece, obs)

    def cache(self, start, hidden):
        """Retire d'un objet les faces qu'une autre pièce cache : hidden(points) -> vrai."""
        self.caches.append((start, hidden))
        for obs in self.pieces.values():
            for ob in obs:
                if ob.name.startswith(start):
                    L.cull(ob, hidden)
        return self

    def poser(self, piece, ob):
        """Comme put, pour un objet maillé après coup : ce qu'on a déjà demandé d'en cacher l'est aussi."""
        for start, hidden in self.caches:
            if ob.name.startswith(start):
                L.cull(ob, hidden)
        return self.put(piece, ob)

    def fermer(self):
        """Maille le haut d'un vêtement resté sans manches."""
        if self.corsage:
            self.corsage()

    def paint(self, **recipes):
        self.recipes.update(recipes)

    def tile(self, **swatches):
        self.swatches.update(swatches)

    def finesse(self, start, value):
        """Finesse de peinture des objets dont le nom commence par start : nombre ou fonction(points)."""
        self.dense[start] = value

    def zone(self, start, fn):
        """Zones de dépliage à ne pas mélanger, pour un objet : fonction(points) -> numéros."""
        self.zones[start] = fn

    def _density(self, ob, p):
        for start in sorted(self.dense, key=len, reverse=True):
            if ob.name.startswith(start):
                v = self.dense[start]
                return np.asarray(v(p), F) if callable(v) else np.full(len(p), v, F)
        return np.ones(len(p), F)

    def _regions(self, ob, p):
        for start, fn in self.zones.items():
            if ob.name.startswith(start):
                return fn(p)
        return None

    def _secours(self):
        """Une matière sans recette. « x_bras » : l'étoffe x de l'autre côté de la couture (couture.py) ;
        une matière oubliée reçoit une recette ordinaire selon son nom, et on le dit."""
        import teintes as E
        kinds = (('cuir', E.cuir((46, 32, 24), (100, 70, 48))), ('metal', lambda t: E.acier(t)), ('bois', lambda t: M.timber(t, (62, 44, 30), (124, 92, 62), 3)),
                 ('corde', lambda t: M.cord(t, (92, 74, 50), (168, 144, 102), 0.0060)), ('drap', lambda t: E.drap(t, (56, 50, 46), (112, 104, 96))), ('noir', E.uni((15, 13, 13))))
        for obs in self.pieces.values():
            for ob in obs:
                for s in ob.material_slots:
                    name = s.material.name
                    if name in self.recipes or name in self.swatches:
                        continue
                    if name.endswith('_bras') and name[:-5] in self.recipes:
                        self.recipes[name] = E.au_bras(self.recipes[name[:-5]])
                    else:
                        self.recipes[name] = next((r for k, r in kinds if name.startswith(k)), E.uni((110, 104, 98)))
                        say('RECETTE MANQUANTE :', name, 'sur', ob.name)

    def livrer(self, **more):
        os.makedirs(DEST, exist_ok=True)
        base = os.path.join(DEST, self.name)
        self.fermer()
        if self.tout is not None:    # le jeu ouvre la manche autour de cette aisselle (soft_joints.gd)
            json.dump({'aisselle': self.tout.aisselle}, open(base + '.json', 'w'))
        self._secours()
        options = dict(QUALITY)
        options.update(more)
        if LEGER:
            say('sommets rentrés sous une autre épaisseur :', enfoncer(self.pieces))
        say('faces invisibles retirées de', self.name, ':', epure(self.pieces))
        for obs in self.pieces.values():   # un objet vidé n'a plus rien à peindre
            obs[:] = [ob for ob in obs if len(ob.data.polygons)]
        import bpy
        mine = {ob.name for obs in self.pieces.values() for ob in obs}
        for ob in bpy.data.objects:   # corps, arme et bouclier partagent l'origine : pas d'ombre de l'un sur l'autre
            ob.hide_render = ob.type == 'MESH' and ob.name not in mine
        out = T.finish(self.pieces, base + '.png', base + '.glb', self.recipes, self.swatches, density=self._density,
                       regions=self._regions, shadows=self.shadows, **options)
        both = sum(n * (2 if k.endswith('_d') and k[:-2] + '_g' not in out else 1) for k, n in out.items())
        say('fini :', self.name, sum(out.values()), 'triangles, avec les membres en miroir', both)
        return out


def _sphere(n, seed=5):
    """Directions réparties sur une sphère (spirale)."""
    k = (np.arange(n) + 0.5) / n
    y, a = 1 - 2 * k, np.arange(n) * 2.399963 + seed
    r = np.sqrt(1 - y * y)
    return np.stack([r * np.cos(a), y, r * np.sin(a)], 1)


def enfoncer(pieces, cover=0.015, poke=0.006, push=0.0055, least=100):
    """Rentre ce qui est caché sous une autre épaisseur (la manche sous la pèlerine). Allégées chacune
    de leur côté, deux surfaces proches se traversent, et celle du dessous, peinte à l'ombre, perce en
    taches noires. Ne touche qu'aux sommets entourés de sommets cachés : les bords restent en place.
    least : triangles d'un morceau qui compte (une verrue posée sur un chapeau n'y rentre pas). Rend le
    nombre de sommets rentrés."""
    from mathutils.bvhtree import BVHTree
    moved = 0
    for piece, obs in pieces.items():
        if piece == 'tete' or piece.startswith('poing'):   # les yeux sous les paupières, les doigts
            continue
        big = [ob for ob in obs if len(ob.data.polygons) >= least and ob.get('variante') is None]
        trees = [BVHTree.FromPolygons([v.co for v in ob.data.vertices], [f.vertices for f in ob.data.polygons]) for ob in big]
        for ob in big:
            me = ob.data
            under, over = np.zeros(len(me.vertices), bool), np.zeros(len(me.vertices), bool)
            others = [t for t, o in zip(trees, big) if o is not ob]
            for v in me.vertices:
                n = v.normal
                for tree in others:
                    m = tree.ray_cast(v.co + n * 0.0003, n, cover)[1]
                    under[v.index] |= m is not None and m.dot(n) > 0.2
                    m = tree.ray_cast(v.co - n * 0.0003, -n, poke)[1]
                    over[v.index] |= m is not None and m.dot(n) > 0.2
            around = [[] for _ in me.vertices]
            for e in me.edges:
                a, b = e.vertices
                around[a].append(b)
                around[b].append(a)
            go = []
            large = _grands(me, least)
            for i, near in enumerate(around):
                if not large[i]:
                    continue
                if near and under[i] and np.mean(under[near] | over[near]) >= 0.8 or near and over[i] and np.mean(under[near]) >= 0.6:
                    go.append(i)
            for i in go:
                v = me.vertices[i]
                v.co = v.co - v.normal * (push if under[i] else push + 0.003)
            moved += len(go)
    return moved


def _grands(me, least):
    """Pour chaque sommet : son morceau a au moins least triangles."""
    n = len(me.vertices)
    e = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get('vertices', e)
    e = e.reshape(-1, 2)
    lab = np.arange(n)
    while True:
        low = np.minimum(lab[e[:, 0]], lab[e[:, 1]])
        new = lab.copy()
        np.minimum.at(new, e[:, 0], low)
        np.minimum.at(new, e[:, 1], low)
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    first = np.array([f.vertices[0] for f in me.polygons], np.int64)
    size = np.array([len(f.vertices) - 2 for f in me.polygons])
    return np.bincount(lab[first], size, n)[lab] >= least


def epure(pieces, rays=56, allow=0):
    """Retire les faces qu'on ne peut jamais voir : cachées de tous côtés par la même pièce rigide.
    Une face vue de dos ne cache rien (le jeu ne la dessine pas) ; une face voisine d'une face vue
    reste, par prudence. Rend le nombre retiré."""
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    ways = [Vector(d) for d in _sphere(rays * 2)]
    gone = 0
    for piece, obs in pieces.items():
        verts, polys, owner = [], [], []
        for k, ob in enumerate(obs):
            base = len(verts)
            verts.extend(v.co.copy() for v in ob.data.vertices)
            for f in ob.data.polygons:
                polys.append([base + i for i in f.vertices])
                owner.append((k, f.index))
        if not polys:
            continue
        tree = BVHTree.FromPolygons(verts, polys, epsilon=0.0)
        dead = [set() for _ in obs]
        for vs, (k, index) in zip(polys, owner):
            co = [verts[i] for i in vs]
            c = sum(co, Vector()) / len(co)
            n = obs[k].data.polygons[index].normal
            if n.length < 0.5:
                continue
            spots = [c] + [c * 0.22 + q * 0.78 for q in co]
            seen = 0
            for w in ways:
                if w.dot(n) < 0.06:
                    continue
                for q in spots:
                    at = q + n * 0.00025
                    out = True
                    for _ in range(6):
                        hit, m, _i, d = tree.ray_cast(at, w)
                        if hit is None:
                            break
                        if m.dot(w) > 0:      # vue de face par celui qui regarde : elle cache
                            out = False
                            break
                        at = hit + w * 0.0002
                    if out:
                        seen += 1
                        break
                if seen > allow:
                    break
            if seen <= allow:
                dead[k].add(index)
        for ob, lost in zip(obs, dead):
            if not lost or ob.get('variante') is not None:
                continue
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bm.faces.ensure_lookup_table()
            lost = [i for i in lost if all(f.index in lost for v in bm.faces[i].verts for f in v.link_faces)]
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in lost], context='FACES')
            bm.to_mesh(ob.data)
            bm.free()
            gone += len(lost)
    return gone


def fresh():
    """Page blanche dans Blender."""
    L.FIELDS.clear()
    L.PLACES.clear()
    T.AVANT.clear()
    forme.clear()


def dress_as_field(ob, field):
    """La peinture relira les détails dans ce volume."""
    L.FIELDS[ob.name] = field
    return ob


# --- Aperçu rapide : argile, sans peinture ------------------------------------------

def clay(path, objects=None, views=((0.45, 0.10), (1.55, 0.05), (0.0, 0.05)), target=(0, 1.60, 0), radius=0.24, size=(420, 480), samples=12, keep_hidden=False):
    """Rendu d'argile des objets présents (lacet, hauteur) côte à côte, pour juger la sculpture."""
    import bpy
    from mathutils import Matrix, Vector
    from PIL import Image
    scene = bpy.context.scene
    if objects is not None:
        for ob in bpy.data.objects:
            ob.hide_render = ob.type == 'MESH' and ob not in objects
    mat = bpy.data.materials.new('argile')
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (0.62, 0.55, 0.50, 1)
    bsdf.inputs['Roughness'].default_value = 0.75
    keep = {}
    for ob in bpy.data.objects:
        if ob.type == 'MESH':
            keep[ob.name] = [s.material for s in ob.material_slots]
            for s in ob.material_slots:
                s.material = mat
    sun = bpy.data.objects.new('soleil', bpy.data.lights.new('soleil', 'SUN'))
    sun.data.energy, sun.data.angle = 3.2, 0.05
    scene.collection.objects.link(sun)
    if scene.world is None:
        scene.world = bpy.data.worlds.new('monde')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.75, 1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.55
    cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = radius * 2 * max(1.0, size[0] / size[1])   # le plus grand côté
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'Standard'
    shots = []
    for k, (yaw, lift) in enumerate(views):
        way = np.array([math.sin(yaw) * math.cos(lift), math.sin(lift), -math.cos(yaw) * math.cos(lift)])  # du sujet vers l'appareil
        at = Vector(forme.vec(target))
        eye = at + Vector(forme.vec(way * 3.0))
        cam.location = eye
        cam.rotation_euler = (at - eye).to_track_quat('-Z', 'Y').to_euler()
        light = np.array([math.sin(yaw - 0.7), 1.0, -math.cos(yaw - 0.7)])
        sun.rotation_euler = (-Vector(forme.vec(light))).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = '%s.%d.png' % (path, k)
        bpy.ops.render.render(write_still=True)
        shots.append(Image.open(scene.render.filepath).convert('RGB'))
    sheet = Image.new('RGB', (size[0] * len(shots), size[1]))
    for k, s in enumerate(shots):
        sheet.paste(s, (size[0] * k, 0))
        os.remove('%s.%d.png' % (path, k))
    sheet.save(path)
    for ob in bpy.data.objects:
        if ob.name in keep:
            for s, m in zip(ob.material_slots, keep[ob.name]):
                s.material = m
            if not keep_hidden:
                ob.hide_render = False
    for ob in (sun, cam):
        bpy.data.objects.remove(ob)
    say('argile :', path)


# --- Montage d'argile : toutes les pièces à leur place sur le squelette au repos -------

JOINTS = {'torse': (0, 0, 0), 'bassin': (0, 0, 0), 'tete': (0, 0, 0), 'bras_d': tuple(SHOULDER), 'avant_bras_d': tuple(SHOULDER + ELBOW),
          'poing_d': tuple(SHOULDER + ELBOW + HAND), 'cuisse_d': tuple(HIP), 'tibia_d': tuple(HIP + KNEE), 'pied_d': tuple(HIP + KNEE)}


def apercu(perso, path, views=((0.45, 0.10), (3.6, 0.12)), target=(0, 0.92, 0), radius=1.02, size=(620, 760), samples=10, extra=()):
    """Le personnage entier en argile, avant toute peinture. extra : (objets, décalage)."""
    import bpy
    from mathutils import Matrix
    made = []
    done = set()

    def show(ob, at, mirror=False, turn=False):
        c = bpy.data.objects.new('apercu_' + ob.name, ob.data)
        bpy.context.collection.objects.link(c)
        # repère Blender : (x, -z, y)
        m = Matrix.Translation((at[0], -at[2], at[1]))
        if turn:   # le poing : l'avant-bras vient d'en haut
            m = m @ Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))
        if mirror:
            m = Matrix.Scale(-1, 4, (1, 0, 0)) @ m
        c.matrix_world = m
        for i, s in enumerate(ob.material_slots):
            c.material_slots[i].link = 'DATA'
        made.append(c)
    for piece, obs in perso.pieces.items():
        side = piece[-2:]
        for ob in obs:
            if side == '_g':
                base = piece[:-2] + '_d'
                show(ob, (-JOINTS[base][0],) + tuple(JOINTS[base][1:]), False, False)
                continue
            show(ob, JOINTS.get(piece, (0, 0, 0)), False, piece.startswith('poing'))
            if side == '_d' and piece[:-2] + '_g' not in perso.pieces:
                show(ob, JOINTS[piece], True, piece.startswith('poing'))
        done.add(piece)
    for obs, at in extra:
        for ob in obs:
            show(ob, at)
    for ob in bpy.data.objects:
        if ob.type == 'MESH':
            ob.hide_render = ob not in made
    clay(path, None, views, target, radius, size, samples, keep_hidden=True)
    for c in made:
        bpy.data.objects.remove(c)
    for ob in bpy.data.objects:
        ob.hide_render = False
