"""Atelier des bêtes et montures d'Opus (PNJ 26 à 38) : articulations du jeu, sculpture, pelage,
mèches de silhouette, yeux, griffes, sortie.

Tout se sculpte dans le repère de la bête au repos (y en haut, -z devant, mètres) ; Bete range
ensuite chaque pièce dans le repère de son os (src/view/animal_view.gd), si bien qu'au repos le jeu
remonte exactement ce qui a été sculpté, et que les pattes se plient aux mêmes endroits qu'avant.

Un modèle se lance ainsi : /tmp/bv/bin/python canides.py <copie du jeu> <sortie> 30.1 [brouillon]
"""
import json
import math
import os
import re
import sys
import time

import bpy
import bmesh  # après bpy, qui l'apporte
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else os.path.abspath(os.path.join(HERE, '../../../..'))
for folder in (HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'troll'), os.path.join(GAME, 'tools', 'blender')):
    if folder not in sys.path:
        sys.path.insert(0, folder)

import forme  # noqa: E402
import kit  # noqa: E402
import vite  # noqa: E402,F401  (remplace les calculs lents : avant les autres)
import opus_lib as L  # noqa: E402
import opus_peinture as T  # noqa: E402
import pelage  # noqa: E402

F = np.float32
DRAFT = 'brouillon' in sys.argv
LEGER = 'leger' in sys.argv[3:]   # la version rangée dans le jeu : mêmes formes, moins de triangles
## Part des triangles gardée : volumes sculptés (tête à part), nombre de mèches (en deux tronçons au
## plus, et plates quand on ne voit pas leur dessous) et petites pièces des sacs (boucles, cordes, crins).
PARTS = {'volume': 0.40, 'tete': 0.46, 'meches': 0.90, 'troncons': 2, 'sac': 0.55}
# Pattes : les mêmes cotes que LEG_PARTS d'animal_view.gd (tests/gestures_test.gd les compare).
LEG_SLACK = {'avant': 1.02, 'arriere': 1.09}
LEG_KNEE = {'avant': 0.52, 'arriere': 0.50}
QUADRUPED = ['corps', 'tete', 'avant', 'avant_bas', 'avant_pied', 'arriere', 'arriere_bas', 'arriere_pied']


def shapes():
    """SHAPES d'animal_view.gd : la seule source des cotes."""
    source = open(os.path.join(GAME, 'src/view/animal_view.gd'), encoding='utf-8').read()
    block = source[source.index('const SHAPES := {') + len('const SHAPES := '):]
    block = re.sub(r'#.*', '', block[:block.index('\n}') + 2])
    return eval(block, {'Color': lambda *c: c, 'true': True, 'false': False})


class Bete:
    """Une bête : ses cotes, ses os, ses pièces. origin et turn : l'os de chaque pièce au repos."""

    def __init__(self, kind, folder, family='betes'):
        forme.clear()
        L.FIELDS.clear()
        L.PLACES.clear()
        s = shapes()[kind]
        self.kind, self.folder, self.family, self.s = kind, folder, family, s
        self.view = None                                     # cadrage du gros plan (frame)
        self.leg, self.long, self.wide, self.deep, self.hump, self.thick = (float(s.get(k, 0)) for k in ('leg', 'long', 'wide', 'deep', 'hump', 'thick'))
        self.hi = self.leg + self.deep                       # le dos
        self.down = self.leg + 0.06                          # épaules et hanches
        self.x = self.wide * 0.5 - self.thick * 0.6          # écart des pattes
        self.zf, self.zb = -0.36 * self.long, 0.36 * self.long
        self.neck = np.array([0, self.leg + self.deep * 0.75 + self.hump, -self.long * 0.45])
        self.bones = {'corps': (np.eye(3), np.zeros(3)), 'tete': (np.eye(3), self.neck)}
        for name, sign, z in (('avant', 1, self.zf), ('arriere', -1, self.zb)):
            full = self.down * LEG_SLACK[name]
            up, low = full * LEG_KNEE[name], full * (1 - LEG_KNEE[name])
            a = sign * math.acos((up * up + self.down ** 2 - low * low) / (2 * up * self.down))
            hip, sole = np.array([self.x, self.down, z]), np.array([self.x, 0, z])
            joint = hip + L.turn(a) @ np.array([0, -up, 0])
            d = L.unit(sole - joint)
            self.bones[name] = (L.turn(a), hip)
            self.bones[name + '_bas'] = (L.turn(math.atan2(-d[2], -d[1])), joint)
            self.bones[name + '_pied'] = (np.eye(3), sole)
        self.pieces = {p: [] for p in QUADRUPED}
        self.recipes, self.swatches, self.shadows, self.lamps = {}, {}, {}, []
        self.weights = {}
        self.start = time.time()

    def joint(self, name):
        return self.bones[name][1]

    # --- pièces ---

    def bone(self, piece):
        return self.bones.get(piece, (np.eye(3), np.zeros(3)))

    def put(self, piece, ob, recipe=None, weight=None):
        """Range un objet sculpté (repère de la bête) dans sa pièce. recipe : sa peinture, qui
        recevra les points dans le repère de la bête."""
        R, o = self.bone(piece)
        old = L.PLACES.get(ob.name)                          # déjà posé sur la bête (sacoche…) : les deux poses se suivent
        L.place(ob, -(R.T @ o), matrix=R.T)
        if old:
            L.PLACES[ob.name] = (R.T @ old[0], R.T @ old[1] - R.T @ o, old[2])
        self.pieces.setdefault(piece, []).append(ob)
        if recipe is not None:
            for slot in ob.material_slots:
                self.recipes[slot.material.name] = self.seen(piece, recipe)
        if weight is not None:
            self.weights[ob.name] = weight
        return ob

    def seen(self, piece, recipe):
        """La recette, qui voit la pièce à sa place dans la bête au repos."""
        R, o = (a.astype(F) for a in self.bone(piece))

        def paint(t):
            other = T.Texels(**t.__dict__)
            other.P, other.N, other.F = t.P @ R.T + o, t.N @ R.T, t.F @ R.T
            return recipe(other)
        return paint

    def bag(self, piece, bag, recipes=None, angle=50, fix=True, weight=None, whole=None):
        """Range un sac de pièces paramétrées (Kitbag, repère de la bête). whole : gardé entier dans le
        jeu ; toujours vrai des nappes à deux faces (fix=False), que l'allègement troue."""
        out = []
        for ob in bag.objects('%s_%s' % (piece, len(self.pieces.get(piece, []))), angle, fix):
            name = ob.material_slots[0].material.name
            if LEGER and not (not fix if whole is None else whole):
                alleger(ob, PARTS['sac'], angle)
            out.append(self.put(piece, ob, (recipes or {}).get(name), weight))
        return out

    def lamp(self, piece, at, color, energy=1.0, reach=2.0):
        """Petite lampe portée par une pièce (at : repère de la bête), pour les images de nuit et le jeu."""
        R, o = self.bone(piece)
        self.lamps.append({'piece': piece, 'at': [round(float(v), 3) for v in R.T @ (np.asarray(at, float) - o)],
                           'color': list(color), 'energy': energy, 'range': reach})

    # --- sortie ---

    def stance(self):
        """La bête debout, au repos : [pièce, nom, sa place (matrice 4 x 4)]. Une patte n'est faite que pour la droite : la gauche est son miroir."""
        out = []
        for piece, (R, o) in self.bones.items():
            at = np.eye(4)
            at[:3, :3], at[:3, 3] = R, o
            out.append((piece, piece, at))
            if piece.startswith(('avant', 'arriere')):
                out.append((piece, piece + '_g', np.diag([-1.0, 1.0, 1.0, 1.0]) @ at))
        return out

    def card(self):
        """Ce que garder.py doit savoir pour ranger la bête entière : ses pièces à leur place, et les matières que le jeu ne teint pas."""
        return {'zones': {'': 0, 'metal': 7, 'lueur': 8},
                'stance': [['%s_%s' % (self.family, piece), name, [round(float(v), 5) for v in at.T.ravel()]] for piece, name, at in self.stance()]}

    def frame(self, at, radius):
        """Cadrage du gros plan : centre (repère de la bête) et rayon."""
        self.view = [round(float(v), 3) for v in at] + [radius]

    def finish(self, size=None, density=None, regions=None, relief=0.85, ao_distance=None, **more):
        pieces = {'%s_%s' % (self.family, p): obs for p, obs in self.pieces.items() if obs}  # comme leur image
        os.makedirs(self.folder, exist_ok=True)
        weights = self.weights

        def dense(ob, p):
            w = weights.get(ob.name)
            w = np.ones(len(p), F) if w is None else np.full(len(p), w, F) if np.isscalar(w) else np.asarray(w(p @ L.PLACES[ob.name][0] - (L.PLACES[ob.name][0].T @ L.PLACES[ob.name][1])), F)
            return w * (density(ob, p) if density else 1.0)
        size = size or (1024 if DRAFT else 2048)
        out = T.finish(pieces, os.path.join(self.folder, self.family + '.png'), os.path.join(self.folder, self.family + '.glb'),
                       self.recipes, self.swatches, size=size, samples=8 if DRAFT else 24, density=dense, regions=regions,
                       relief=relief, shadows=self.shadows, ao_distance=ao_distance or max(0.10, self.deep * 0.45), **more)
        file = os.path.join(self.folder, 'lumieres.json')
        if self.lamps:
            json.dump(self.lamps, open(file, 'w'))
        elif os.path.exists(file):
            os.remove(file)
        if self.view:
            json.dump(self.view, open(os.path.join(self.folder, 'cadre.json'), 'w'))
        json.dump(self.card(), open(os.path.join(self.folder, self.family + '.json'), 'w'))
        print('DURÉE %.0f s' % (time.time() - self.start), flush=True)
        return out


def alleger(ob, share, angle=50, least=48):
    """Garde cette part des triangles d'un petit objet ; en dessous de least, il reste entier."""
    count = kit.triangles([ob])
    if count * share < least:
        return ob
    forme.only(ob)
    m = ob.modifiers.new('m', 'DECIMATE')
    m.ratio = share
    bpy.ops.object.modifier_apply(modifier='m')
    return forme.soft(ob, angle)


# --- Volumes ---------------------------------------------------------------------------

STEP = 1.5 if DRAFT else 1.0


def boucher(ob, sides=8):
    """L'allègement perd parfois un ou deux triangles : on referme ces petits trous. Les grands bords
    (une pièce qui sort de son volume, cachée dans une autre) restent ouverts."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    follow = {}                                                       # le long du trou : sommet -> suivant, à rebours des faces voisines
    for e in bm.edges:
        if e.is_boundary:
            follow.setdefault(e.link_loops[0].link_loop_next.vert, []).append(e.link_loops[0].vert)
    closed = []
    while follow:
        ring, v = [], next(iter(follow))
        while v in follow:
            ring.append(v)
            v = follow.pop(v)[0]
        if v is ring[0] and 3 <= len(ring) <= sides:
            closed.append(bm.faces.new(ring))
    if closed:
        bmesh.ops.triangulate(bm, faces=closed)
        bm.to_mesh(ob.data)
        print('   %s : %d trou(s) refermé(s)' % (ob.name, len(closed)), flush=True)
    bm.free()


def _objet(self, name, mat, tris, weight=None, factor=0.003, keep_largest=True, detail=None, tidy=True):
    """Volume.object pour le modèle du jeu. L'allègement de Blender replie des centaines de faces à ce
    compte de triangles (taches noires) ; celui de pyfqmr, presque aucune."""
    import pyfqmr
    v, q = self.mesh()
    if keep_largest:
        v, q = L.largest(v, q)
    share = PARTS['tete' if name.startswith('tete') else 'volume']
    small = pyfqmr.Simplify()
    small.setMesh(np.asarray(v, float), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]).astype(np.int32))
    small.simplify_mesh(target_count=int(max(min(tris, 120), tris * share)), aggressiveness=4, preserve_border=False, verbose=False)
    v, t, _ = small.getMesh()
    ob = L.raw_object(name, v, np.asarray(t, np.int32), mat)
    if tidy:
        L.unfold(ob, self, 4)
    boucher(ob)
    L.own_normals(ob, self)
    L.FIELDS[ob.name] = detail or self
    return ob


if LEGER:
    L.Field.object = _objet


def vol(x, y, z, pas):
    """Volume vide entre ces bornes ; pas : finesse (m), plus grossière en brouillon."""
    return vite.Volume(L.ticks(*x, pas * STEP), L.ticks(*y, pas * STEP), L.ticks(*z, pas * STEP))


def raccord(trunk, limb, k=0.05, sink=(0.004, 0.030), end=(0.022, 0.060)):
    """Le tronc vient à la rencontre d'un membre : un congé lisse, qui plonge ensuite sous la peau du
    membre. Au repos la jointure ne se voit plus ; en mouvement, le membre tourne dans ce congé."""
    lo, hi = (np.array([a[i] for a in limb.ax]) for i in (0, -1))
    w = trunk.window(lo, hi)
    if w is None:
        return trunk
    sl, X, Y, Z = w
    P = np.stack([np.broadcast_to(a, np.broadcast_shapes(X.shape, Y.shape, Z.shape)) for a in (X, Y, Z)], -1).reshape(-1, 3)
    t = trunk.d[sl]
    m = limb.value(P).reshape(t.shape)
    m = m + 0.014 * L.step(sink[0], sink[1], t) + 0.40 * L.step(end[0], end[1], t)
    h = np.maximum(k - np.abs(t - m), 0) / k
    trunk.d[sl] = (np.minimum(t, m) - h * h * k * 0.25).astype(F)
    return trunk


class Tete:
    """Repère d'une tête : x à droite, y en haut, f devant, en mètres avant l'échelle s."""

    def __new__(cls, field, origin, pitch=0.0, s=1.0):
        import opus_anatomie as A

        class Local(A.Local):
            def inv(self, P):
                """Points de la bête -> repère de la tête (x, y, f)."""
                q = (np.asarray(P, F) - self.o.astype(F)) @ self.R.astype(F) / F(self.s)
                return q * np.array([1, 1, -1], F)

            def way(self, x, y, f):
                """Direction du repère de la tête, dans celui de la bête."""
                return L.unit(self.R @ np.array([x, y, -f], float))

            def loft(self, points, side, top, bottom=None, k=0.012, n=24, op='add', up=(0, 1, 0)):
                sz = lambda v: None if v is None else np.asarray(v, float) * self.s if not np.isscalar(v) else v * self.s
                self.field.loft(self.pts(points), sz(side), sz(top), sz(bottom), k * self.s, n, op, self.R @ np.array([up[0], up[1], -up[2]], float))
        return Local(field, origin, pitch, s)


def habiller(b, fields, guide, coat, tris, where=None, puff=0.11, skin=None, dense=None, thin=None, big=None, small=None, seed=20, strand=0.0014, **paint_more):
    """Du volume à la pièce peinte : gonfle le poil, allège, range et peint. fields : {nom: volume} ;
    where : {nom: pièce} quand ils diffèrent ; tris : {nom: triangles} ; skin : {nom: fn(t, c, h)}
    pour la peau nue ; dense : {nom: finesse de l'image (nombre ou fn(points))} ; thin : {nom:
    fn(points)} pour garder plus de triangles par endroits. Rend {nom: (volume, volume lisse, mèches)}."""
    where, skin, dense, thin = where or {}, skin or {}, dense or {}, thin or {}
    out = {}
    for k, (n, f) in enumerate(fields.items()):
        one = pelage.Couche(f, guide, seed=seed + k, **{**dict(long=1.05, wide=0.27, space=0.24, lift=puff, messy=0.20), **(big or {})})
        two = pelage.Couche(f, guide, seed=seed + 20 + k, **{**dict(long=0.56, wide=0.105, space=0.115, lift=0.024, messy=0.18, bend=0.6), **(small or {})})
        plain = f.copy()
        one.relief(f, 1.0)
        ob = f.object(n, 'pelage_' + n, tris[n], weight=thin.get(n), factor=0.004)

        def paint(t, one=one, two=two, bare=skin.get(n)):
            c, h = pelage.peindre(t, one, two, coat, strand=strand, **paint_more)
            return bare(t, c, h) if bare else (c, h)
        b.put(where.get(n, n), ob, paint, dense.get(n, 1.0))
        out[n] = (f, plain, one)
    return out


def autre_cote(limb, side=-1):
    """Le même membre, vu de l'autre côté du corps (il est symétrique en travers)."""
    if side > 0:
        return limb
    m = limb.copy()
    m.ax = [(-limb.ax[0][::-1]).copy(), limb.ax[1], limb.ax[2]]
    m.d = limb.d[::-1].copy()
    return m


def attacher(b, fields, k=0.05, neck=0.06, sink=(0.004, 0.030), end=(0.022, 0.060)):
    """Congés du tronc vers les quatre membres et le cou (neck None : le cou est déjà fondu)."""
    for limb in ('avant', 'arriere'):
        for side in (1, -1):
            raccord(fields['corps'], autre_cote(fields[limb], side), k, sink, end)
    if neck is not None:
        raccord(fields['corps'], fields['tete'], neck, sink, end)


def yeux(b, hd, eye, r, gaze, recipe, mat='lueur_oeil', weight=2.6, blind=None):
    """Les deux yeux ; eye, gaze : côté droit, repère de la tête. blind : recette d'un œil gauche
    différent (aveugle)."""
    bag = L.Kitbag()
    for k in (1, -1):
        oeil(bag, 'oeil_voile' if blind and k < 0 else mat, hd.at(eye[0] * k, eye[1], eye[2]), hd.way(gaze[0] * k, gaze[1], gaze[2]), (r - 0.0002) * hd.s)
    b.bag('tete', bag, {mat: recipe, 'oeil_voile': blind}, weight=weight)


class Coiffeur:
    """Plante les mèches de silhouette d'une bête habillée."""

    def __init__(self, b, dressed, guide, palette, coat, mat='poil', more=1.0):
        self.b, self.dressed, self.guide, self.palette, self.coat, self.mat, self.more = b, dressed, guide, palette, coat, mat, more
        self.count, self.mask = 0, None                      # mask(points) : 0 là où aucune mèche ne pousse

    def __call__(self, source, space, where, piece=None, guide=None, coat=None, **how):
        """space : écart entre mèches (m) ; where(points, normales) : 0 à 1 ; how : voir touffes."""
        f, plain, _ = self.dressed[source]
        f = how.pop('field', f)
        self.count += 1
        seed = how.pop('seed', self.count)
        more = self.more
        if LEGER:
            more *= PARTS['meches']
        keep = where if self.mask is None else lambda q, n: where(q, n) * self.mask(q)
        roots, _ = pelage.semer(plain, lambda q: np.full(len(q), space / math.sqrt(more)), seed, keep)
        if len(roots) == 0:
            return None
        mat, palette = how.pop('mat', self.mat), how.pop('palette', self.palette)
        ob = touffes('meches_%s_%d' % (source, self.count), mat, f, roots, guide or self.guide, palette, coat or self.coat, seed=seed, **how)
        return self.b.put(piece or source, ob)


def couture(field, a=-0.004, b=0.030):
    """Où planter des mèches qui cachent la jointure avec un autre volume : juste au-dessus de lui."""
    return lambda q, n: L.step(a - 0.008, a, field.value(q)) * L.step(b + 0.012, b, field.value(q))


def reunir(a, b, k=0.02):
    """Volume a, réuni à b sur la grille de a : des mèches plantées dessus passent d'un volume à
    l'autre sans plonger dans la jointure."""
    u = a.copy()
    X, Y, Z = np.meshgrid(*u.ax, indexing='ij')
    v = b.value(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(F)).reshape(u.d.shape)
    h = np.maximum(F(k) - np.abs(u.d - v), 0) / F(k)
    u.d = (np.minimum(u.d, v) - h * h * F(k) * 0.25).astype(u.d.dtype)
    return u


def band(v, a, b, soft=0.03):
    """1 entre a et b, 0 dehors, bords doux."""
    return L.step(a - soft, a + soft, v) * L.step(b + soft, b - soft, v)


# --- Mailles des mèches ----------------------------------------------------------------

def mesh(name, mat, verts, faces, uvs, normals, grads=None):
    """Objet dont les normales sont données (par sommet) ; faces : triangles ou quads."""
    ob = L.raw_object(name, verts, np.asarray(faces, np.int32), mat)
    me = ob.data
    me.uv_layers.new(name='param').uv.foreach_set('vector', np.asarray(uvs, F).ravel())
    index = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', index)
    me.attributes.new('wn', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', np.asarray(normals, F)[index].ravel())
    me.attributes.new('grad', 'FLOAT', 'POINT').data.foreach_set('value', np.zeros(len(verts), F) if grads is None else np.asarray(grads, F))
    return ob


class Palette:
    """Teintes d'une matière de mèches : une variante de l'échantillon par couleur (racine, pointe)."""

    def __init__(self, *colors):
        self.root = np.array([c[0] for c in colors], F)
        self.tip = np.array([c[1] for c in colors], F)
        self.mean = self.root * 0.4 + self.tip * 0.6

    @classmethod
    def of(cls, *tips, root=0.52):
        return cls(*[(tuple(v * root for v in c), c) for c in tips])

    def pick(self, colors, rnd=None, blur=14.0):
        """Variante la plus proche de chaque couleur (blur : hésitation, en niveaux)."""
        c = np.asarray(colors, F)
        if rnd is not None:
            c = c + rnd.normal(0, blur, (len(c), 1)).astype(F)
        return ((c[:, None] - self.mean[None]) ** 2).sum(2).argmin(1)


class Meches(T.Swatch):
    """Échantillon des mèches de silhouette : une tuile par teinte, brins de la racine à la pointe."""

    def __init__(self, palette, long=0.16, wide=0.055, res=1.4, seed=3, strands=9.0, shade=1.0, glow=False, pattern=None):
        super().__init__(None, long, wide, res=res, unit=True, variants=len(palette.root), shade=shade)
        self.palette, self.seed, self.strands, self.pattern = palette, seed, strands, pattern

    def recipe(self, t):
        s, v = t.S, t.V
        k = t.K.astype(np.int32)
        ident = k * 7
        b = pelage._strands(v, s * 1.2, ident.astype(np.int32), np.full(len(t), 1.0 / self.strands, F), self.seed)
        fine = pelage._strands(v, s * 1.6, ident.astype(np.int32) + 50, np.full(len(t), 0.36 / self.strands, F), self.seed + 9)
        up = L.step(0.0, 0.85, s + 0.30 * (b - 0.5))
        c = L.mix(self.palette.root[k], self.palette.tip[k], up)
        across = np.abs(v * 2 - 1)
        light = (0.86 + 0.20 * L.step(0.05, 0.9, s)) * (1 + 0.36 * (b - 0.5) + 0.30 * (fine - 0.5)) * (1 - 0.14 * across ** 2)
        c = c * light[:, None]
        if self.pattern is not None:
            c = self.pattern(c, s, v, k)
        return np.clip(c, 0, 255) * F(self.shade), np.zeros(len(t), F)


RING = np.linspace(0, 1, 4)


def touffes(name, mat, field, roots, guide, palette, coat=None, tones=None, long=1.0, wide=0.24, lift=0.18, thick=0.26,
            sag=0.0, segs=3, seed=1, sink=0.25, soft=0.86, jitter=0.20, bow=0.0, spread=0.30, follow=0.8, way=None, clear=0.0, closed=None):
    """Mèches de silhouette : de vraies touffes plantées en roots, couchées dans le sens du poil, qui
    suivent le corps puis s'en décollent (lift : part de la longueur). coat (robe) ou tones choisit
    la teinte. soft : part de la normale de la peau (mèches fondues dans le pelage). way : sens
    imposé (n, 3). closed : dessous fermé (mèches qu'on voit par en dessous ; oui d'office si elles
    se dressent). Rend l'objet (repère de la bête)."""
    closed = lift > 0.32 if closed is None else closed
    segs = min(segs, PARTS['troncons']) if LEGER else segs
    P = np.asarray(roots, F).reshape(-1, 3)
    n = len(P)
    rnd = np.random.default_rng(seed)
    N = field.normal(P, 0.010)
    D, h = guide(P, N)
    if way is not None:
        D = L.unit(np.broadcast_to(np.asarray(way, float), P.shape)).astype(F)
    scale = rnd.uniform(1 - spread, 1 + spread, n)
    ln, wd = h * long * scale, h * wide * rnd.uniform(0.75, 1.25, n)
    side = np.cross(N, D)
    a = rnd.normal(0, jitter, n)
    D = L.unit(D * np.cos(a)[:, None] + side * np.sin(a)[:, None])
    curl = rnd.normal(0, 0.25, n) + bow
    pts, ups = [P - N * (wd * sink)[:, None] - D * (ln * 0.06)[:, None]], [N]
    d, rise = D, lift * rnd.uniform(0.6, 1.5, n)
    step = ln / segs
    for k in range(segs):
        t = (k + 1) / segs
        m = field.normal(pts[-1], 0.012) if follow > 0 else ups[-1]
        m = np.where((m * ups[-1]).sum(1, keepdims=True) > 0.2, m, ups[-1])
        ups.append(L.unit(ups[-1] * (1 - follow) + m * follow).astype(F))
        flat = L.unit(d - ups[-1] * (d * ups[-1]).sum(1, keepdims=True) * follow)
        s_ = np.cross(ups[-1], flat)
        d = L.unit(flat + ups[-1] * (rise * (0.5 + t))[:, None] + s_ * (curl * t)[:, None] + np.array([0, -sag * t, 0]))
        q = pts[-1] + d * step[:, None]
        v = field.value(q)
        q = q + ups[-1] * np.clip(clear + 0.10 * wd * (1 - t) - v, 0, 0.05)[:, None]
        pts.append(q)
    C, U = np.stack(pts, 1), np.stack(ups, 1)                 # (n, segs + 1, 3)
    if tones is None:
        tones = palette.pick(coat(pelage.Poil(P=P, N=N, s=np.full(n, 0.7, F), s1=np.full(n, 0.7, F), s2=np.full(n, 0.7, F), r=rnd.random(n).astype(F), r1=rnd.random(n).astype(F),
                                              q=rnd.random(n).astype(F), h=h, here=P, U=N[:, 1])), rnd)
    tones = np.broadcast_to(np.asarray(tones), (n,))
    prof = np.interp(np.linspace(0, 1, segs + 1), [0, 0.25, 0.6, 1.0], [0.80, 1.0, 0.70, 0.0])
    T_ = L.unit(np.gradient(C, axis=1))
    B = L.unit(np.cross(T_, U))
    top = np.cross(B, T_)
    w = (wd[:, None] * prof[None])[..., None]
    plate = LEGER and not closed                                 # le jeu : une bande sans arête, moitié moins de triangles
    cols = (0.0, 1.0) if plate else (0.0, 0.5, 1.0)              # bords, et arête au milieu
    m = len(cols)
    base = segs * m + 1                                          # segs anneaux de m points, puis la pointe
    V = np.empty((n, base, 3))
    M = np.empty((n, base, 3))
    for j, v in enumerate(cols):
        x = v * 2 - 1
        row = C + B * w * (x / 2) + top * w * thick * (0.4 if plate else 1 - abs(x))
        own = L.unit(top * (0.6 if x else 1.0) + B * x)
        V[:, j::m][:, :segs] = row[:, :segs]
        M[:, j::m][:, :segs] = L.unit(own * (1 - soft) + U * soft)[:, :segs]
    V[:, -1] = C[:, -1]
    M[:, -1] = L.unit(top[:, -1] * (1 - soft) + U[:, -1] * soft)
    tri, uv = [], []
    s = np.linspace(0, 1, segs + 1)
    pans = ((0, 1),) if plate else ((0, 1), (1, 2), (2, 0)) if closed else ((0, 1), (1, 2))
    for k in range(segs):
        for a, b in pans:
            p, q = k * m + a, k * m + b
            if k < segs - 1:
                r, o = p + m, q + m
                tri += [(p, r, o), (p, o, q)]
                uv += [(s[k], cols[a]), (s[k + 1], cols[a]), (s[k + 1], cols[b]), (s[k], cols[a]), (s[k + 1], cols[b]), (s[k], cols[b])]
            else:
                tri += [(p, base - 1, q)]
                uv += [(s[k], cols[a]), (1.0, 0.5), (s[k], cols[b])]
    tri, uv = np.array(tri), np.array(uv, float)
    faces = (tri[None] + (np.arange(n) * base)[:, None, None]).reshape(-1, 3)
    uvs = np.broadcast_to(uv, (n,) + uv.shape).copy()
    uvs[:, :, 0] += tones[:, None] * T.VARIANT
    flip = rnd.random(n) < 0.5
    uvs[flip, :, 1] = 1 - uvs[flip, :, 1]
    # sens des faces : le dessus doit regarder dehors
    a, b, c = (V.reshape(-1, 3)[faces[:, k]] for k in range(3))
    first = np.tile(np.arange(len(tri)) < (len(tri) if plate else 4), n)                    # les pans du pied : ils regardent dehors
    out = (np.cross(b - a, c - a) * np.repeat(top[:, 0], len(tri), 0)).sum(1)[first]
    uvs = uvs.reshape(-1, 3, 2)
    if np.median(out) < 0:
        faces, uvs = faces[:, ::-1], uvs[:, ::-1]
    return mesh(name, mat, V.reshape(-1, 3), faces, uvs.reshape(-1, 2), M.reshape(-1, 3))


# --- Yeux, griffes, dents -----------------------------------------------------------------

def oeil(bag, mat, centre, gaze, r, front=(0, 0, -1), rings=8, sides=20, cover=1.75):
    """Globe : S (0 à 1) angle depuis la pupille, V le tour (0 : vers l'avant de la bête, 0,25 : le
    haut), pareil pour les deux yeux : le reflet tombe du même côté."""
    g = L.unit(gaze)
    f = np.asarray(front, float)
    u = L.unit(f - g * (f @ g)) if abs(f @ g) < 0.98 else L.unit(np.cross([0, 1, 0], g))
    w = np.array([0, 1.0, 0])
    w = L.unit(w - g * (w @ g) - u * (w @ u))
    a = np.linspace(0, 1, rings) ** 0.85 * cover
    t = np.arange(sides) / sides * math.tau
    P = [np.asarray(centre) + r * (math.cos(b) * g + max(math.sin(b), 1e-3) * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w)) for b in a]
    bag.grid(mat, np.array(P), a / 1.75, np.linspace(0, 1, sides + 1), closed=True)


def iris(inner, outer, ring=(18, 14, 12), white=(150, 138, 128), pupil=(0.30, 0.30), wide=0.80, spark=(0.40, 0.20, 0.13), seed=1, core=(8, 7, 8), dim=1.0):
    """Recette d'un œil. pupil : demi-axes (avant-arrière, haut-bas) en radians ; wide : bord de
    l'iris (rad) ; spark : reflet (angle, tour, rayon) ; dim : lumière (moins de 1 pour un œil
    « lueur_… », que le jeu éclaire déjà)."""
    def paint(t):
        a, v = t.S * 1.75, t.V * math.tau
        x, y = a * np.cos(v), a * np.sin(v)
        ray = L.fbm(np.stack([np.cos(v) * 3.2, np.sin(v) * 3.2, a * 1.2], 1), 1.6, 3, seed)
        fine = L.gnoise(np.stack([np.cos(v) * 11, np.sin(v) * 11, a * 1.5], 1).astype(F), seed + 4)
        k = L.step(min(pupil), wide, a + 0.12 * ray)
        c = L.mix(inner, outer, k) * (1 + 0.34 * ray + 0.16 * fine)[:, None]
        c = c * (0.80 + 0.45 * L.step(0.5, -0.7, y))[:, None]                 # ombre de la paupière, fond éclairé
        c = L.mix(c, ring, L.step(wide * 0.80, wide * 0.98, a))
        c = L.mix(c, white, L.step(wide * 1.02, wide * 1.12, a))
        d = np.sqrt((x / pupil[0]) ** 2 + (y / pupil[1]) ** 2)
        c = L.mix(c, core, L.step(1.08, 0.90, d))
        sx, sy = spark[0] * math.cos(spark[1] * math.tau), spark[0] * math.sin(spark[1] * math.tau)
        c = L.mix(c, (255, 252, 244), L.step(spark[2], spark[2] * 0.6, np.hypot(x - sx, y - sy)))
        c = L.mix(c, np.minimum(c + 60, 255), L.step(spark[2] * 0.9, 0.0, np.hypot(x + sx * 0.9, y + sy * 0.9)) * 0.5)
        return np.clip(c, 0, 255) * F(dim), np.zeros(len(t), F)
    return paint


def griffe(bag, mat, foot, way, up, length, r, bow=0.5, flat=0.62, sides=6, n=5, point=0.10):
    """Griffe ou dent courbe : foot racine, way sens, up dessus ; bow : courbure vers le bas (rad)."""
    way, up = L.unit(way), np.asarray(up, float)
    up = L.unit(up - way * (up @ way))
    pts, d = [np.asarray(foot, float) - way * length * 0.18], way
    for k in range(n):
        a = bow * k / max(n - 1, 1)
        pts.append(pts[-1] + (way * math.cos(a) - up * math.sin(a)) * length * 1.18 / n)
    t = np.linspace(0, 1, n + 1)
    L.tube(bag, mat, np.array(pts), np.maximum(r * (1 - t ** 1.6), r * point), sides, flat=flat, up=up)
    return pts[-1]


def corne(light, dark, seed=1, grain=0.0018, tip=None):
    """Recette de griffe, dent, sabot ou corne : sombre au pied, usée à la pointe, stries en long."""
    def paint(t):
        g = t.G
        s = L.fbm(np.stack([t.V * 1.0, t.S * 0.12, t.V * 0], 1) / F(grain), 0.55, 3, seed)
        m = L.fbm(t.P, 40, 3, seed + 2)
        c = L.mix(dark, light, L.step(0.0, 0.85, g + 0.25 * m)) * (1 + 0.16 * s + 0.10 * m)[:, None]
        if tip is not None:
            c = L.mix(c, tip, L.step(0.72, 1.0, g))
        return c, (0.00025 * s).astype(F)
    return paint


# --- Zones et couleurs ------------------------------------------------------------------

def near(P, c, r, soft=0.55, both=False):
    """1 au centre c, 0 au bord de l'ellipsoïde de rayons r ; both : aussi de l'autre côté."""
    P = np.asarray(P, F)
    d = np.linalg.norm((P - np.asarray(c, F)) / np.asarray(r, F), axis=1)
    if both:
        d = np.minimum(d, np.linalg.norm((P * np.array([-1, 1, 1], F) - np.asarray(c, F)) / np.asarray(r, F), axis=1))
    return L.step(1.0, 1 - soft, d)


def wander(P, freq, amount, seed=1):
    """Points déplacés par un bruit : bords de taches irréguliers."""
    return P + F(amount) * np.stack([L.fbm(P, freq, 2, seed + 11 * k) for k in range(3)], 1)


def along(P, line, radius):
    """(distance à la ligne en parts de radius, part du chemin 0 à 1)."""
    line = L.spline(line, 24)
    d, s = L.seg_dist(P, line)
    return d / F(radius), s / float(L.arc_length(line)[-1])


def dedans(field, P, N, start=0.010, reach=0.075, steps=9):
    """1 là où la peau fait face à une autre peau toute proche : le dedans d'une gueule ouverte."""
    hit = np.zeros(len(P), F)
    for d in np.linspace(start, reach, steps):
        hit = np.maximum(hit, L.step(0.004, -0.004, field.value(P + N * F(d))))
    return hit


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
