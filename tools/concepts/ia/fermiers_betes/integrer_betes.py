"""Met dans le jeu les bêtes de ferme, de cour, du ciel et de l'eau choisies par Alexandre (134, 135 et 136), allégées.

python integrer_betes.py <planches> <sortie> [nom…]      (<planches> : le dossier des 134-mouton/, 135-…/ et 136-…/, avec leurs .glb)
godot --headless --path . -s tools/blender/graver.gd -- --depuis=<sortie> --seulement=<noms>, puis tasser.gd

Un nom du jeu est la bête et le rang de son lieu (src/world/island_styles.gd) : « poule_3 » vit au rivage.
- Moutons et chiens gardent leurs pièces et leurs os (src/view/animal_view.gd) ; leurs formes lointaines viennent de maille_fine.gd.
- Les autres, trop nombreux, tiennent en une seule maille par pose (SMALL) et par distance (LEVELS) : le vert d'un sommet dit sa partie
  (PARTS, le même ordre que dans src/view/small_beasts.gd), le bleu de combien il suit le pli de cette partie (SOFT).
"""
import glob
import json
import os
import struct
import sys
from io import BytesIO

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import alleger  # noqa: E402

# Nom du jeu -> modèle des planches (« %d » : le choix), triangles d'une pièce (les pattes sont dessinées deux fois), ce qui garde plus de détail.
FOUR_LEGS = {
    'brebis': dict(model='134-%d', goal=dict(corps=5000, tete=2900, avant=330, avant_bas=130, avant_pied=150, arriere=400, arriere_bas=140, arriere_pied=150),
                   keep=[('oeil', .45, .0015), ('corne_tete', .40, .003), ('metal', .35, .002)]),
    'chien': dict(model='135-%d-chien', goal=dict(corps=3400, tete=3000, avant=330, avant_bas=150, avant_pied=170, arriere=420, arriere_bas=150, arriere_pied=170),
                  keep=[('oeil', .45, .0015), ('metal', .30, .002), ('dent', .5, .001)]),
}
# De près, à mi-distance, de loin : triangles, et de combien une forme peut bouger (part de la longueur de la bête).
SMALL = {
    'poule': dict(model='135-%d-poule', poses={'': ('repos', None)}, levels=((1700, .012), (650, .025), (230, .06))),
    **{kind: dict(model='136-%d-' + kind, poses={'pose': ('repos', None), 'vol': ('plat', None)}, levels=((1200, .012), (360, .04), (100, .10)))
       for kind in ('mouette', 'corneille', 'moineau', 'pigeon')},
    'poisson': dict(model='136-%d-poisson', poses={'': ('repos', None)}, levels=((700, .012), (170, .05))),
}
LEVELS = ('pres', 'moyen', 'loin')
KEEP = [('oeil', .22, .002), ('bec', .6, .003), ('griffe', .35, .003), ('tarse', .5, .003)]
MORE = {'pigeon': [('rectrice', .30, .003)]} # le messager fait la roue
PARTS = {'corps': 0, 'pliees': 0, 'tete': 1, 'aile_d': 2, 'aile_g': 3, 'patte_d': 4, 'patte_g': 5, 'pattes': 6, 'queue': 7}
# Pièce -> mesure (z, ou x : l'écart au milieu), début et fin du fondu, en unités du modèle : la queue, le bout des ailes, l'échine d'un poisson.
SOFT = {
    'poule': {'corps': ('z', .10, .24)},
    'poisson': {'corps': ('z', -.15, .32), 'queue': ('z', -9, -8)},
    '': {'corps': ('z', .22, .50), 'aile_d': ('x', .25, .75), 'aile_g': ('x', .25, .75)},
}
SIDE = 1024                      # côté de l'image recopiée ; graver.gd la réduit encore
SMEAR = 3                        # flou (pixels de cette image) auquel le jeu la voit
STAIN = .18                      # un triangle dont une couleur s'écarte de plus que ça (part) est recollé
SHRINK = (1, .7, .45, .25, .1, 0) # tailles d'image essayées pour lui
# Nom ou sorte -> de combien éclaircir son image : le jeu a moins de lumière que les planches.
LIFT = {'mouette': .45, 'corneille': .20, 'moineau': .25, 'pigeon': .30, 'poisson': .30, 'poule_1': .25, 'poule_2': .10, 'poule_3': .30,
        'brebis_1': .30, 'brebis_3': .30, 'chien_1': .30, 'chien_3': .25}
WARM = (1.0, 1.0, 1.0)


def card(path):
    """La fiche du modèle (poses, taille) et son image."""
    data = open(path, 'rb').read()
    length = struct.unpack_from('<I', data, 12)[0]
    doc, body = json.loads(data[20:20 + length]), data[28 + length:]
    view = doc['bufferViews'][doc['images'][0]['bufferView']]
    start = view.get('byteOffset', 0)
    return doc['scenes'][doc.get('scene', 0)]['extras'], Image.open(BytesIO(body[start:start + view['byteLength']])).convert('RGB')


def paint(name, picture, out):
    tones = np.asarray(picture.resize((SIDE, SIDE), Image.LANCZOS), np.float32) / 255
    lift = LIFT.get(name, LIFT.get(name.rsplit('_', 1)[0], 0.0))
    if lift:                     # une courbe : les ombres remontent, les blancs ne brûlent pas
        tones = tones ** (1 / (1 + lift))
    tones = np.clip(tones * np.array(WARM, np.float32), 0, 1)
    Image.fromarray((tones * 255 + .5).astype(np.uint8)).save(os.path.join(out, name + '.png'))


def four_legs(name, spec, pieces, out):
    done = {}
    for piece, goal in spec['goal'].items():
        done['%s_%s' % (name, piece)] = alleger.lighten(alleger.seen(pieces[piece]), goal, spec['keep'])
    return done


def posed(kind, pieces, places):
    """Toutes les pièces d'une pose en une seule, chaque surface marquée de sa partie et de sa souplesse."""
    surfaces = []
    for piece, n in places.items():
        turn, at = np.array(n[:9], np.float32).reshape(3, 3), np.array(n[9:], np.float32)
        soft = SOFT.get(kind, SOFT['']).get(piece)
        for s in pieces[piece]:
            weight = np.zeros(len(s['at']), np.float32)
            if soft:
                along = s['at'][:, 2] if soft[0] == 'z' else np.abs(s['at'][:, 0])
                t = np.clip((along - soft[1]) / (soft[2] - soft[1]), 0, 1)
                weight = t * t * (3 - 2 * t)
            surfaces.append(dict(s, at=(s['at'] @ turn.T + at).astype(np.float32), normal=(s['normal'] @ turn.T).astype(np.float32),
                                 material='%s|%d' % (s['material'], PARTS[piece]), soft=weight))
    return surfaces


def coloured(surfaces, whole):
    """La couleur de chaque sommet, relue sur la maille d'avant (l'allègement garde les places) ; rend leur vrai nom aux matières."""
    from scipy.spatial import cKDTree
    out = []
    for s in surfaces:
        same = [w for w in whole if w['material'] == s['material']]
        _, near = cKDTree(np.concatenate([w['at'] for w in same])).query(s['at'])
        material, part = s['material'].split('|')
        color = np.zeros((len(s['at']), 4), np.float32)
        color[:, 1], color[:, 2], color[:, 3] = int(part) / 8, np.concatenate([w['soft'] for w in same])[near], 1
        out.append(dict(s, material=material, color=color))
    return out


def clumped(surfaces, goal):
    """De très loin : les points voisins n'en font qu'un, plumes comprises."""
    import meshoptimizer as mo
    out, total = [], alleger.triangles(surfaces)
    for s in surfaces:
        wish = max(4, round(goal * (len(s['index']) // 3) / total))
        index = np.zeros(len(s['index']), np.uint32)
        count = mo.simplify_sloppy(index, s['index'], s['at'], target_index_count=wish * 3, target_error=1.0)
        if count:
            used, place = np.unique(index[:count], return_inverse=True)
            out.append(dict(s, at=s['at'][used], normal=s['normal'][used], uv=s['uv'][used], index=place.ravel().astype(np.uint32)))
    return out


def mended(form, whole, picture):
    """Les triangles allégés qui débordent de leur morceau d'image (une tache rouge sur une plume) : chacun reprend l'image au
    droit de son milieu sur la maille d'avant, rétrécie s'il le faut. Les plumes cachent la couture."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tones = np.asarray(picture.resize((SIDE, SIDE), Image.LANCZOS).filter(ImageFilter.GaussianBlur(SMEAR)), np.float32) / 255

    def seen_at(uv):
        cell = np.clip((uv * SIDE).astype(int), 0, SIDE - 1)
        return tones[cell[..., 1], cell[..., 0]]
    grid = np.array([(i, j, 4 - i - j) for i in range(5) for j in range(5 - i)], np.float64) / 4 * .94 + .02
    out, fixed = [], 0
    for s in form:
        same = [w for w in whole if w['material'] == s['material']]
        at, _, uv, tris, _ = alleger._all(same)
        tree = BVHTree.FromPolygons(at.tolist(), tris.tolist(), all_triangles=True)
        flat = np.linalg.pinv(np.stack([at[tris[:, 1]] - at[tris[:, 0]], at[tris[:, 2]] - at[tris[:, 0]]], 2).astype(np.float64))
        steps = np.stack([uv[tris[:, 1]] - uv[tris[:, 0]], uv[tris[:, 2]] - uv[tris[:, 0]]], 2).astype(np.float64)
        slope = steps @ flat     # de combien l'image avance quand on avance sur la bête

        def under(point):
            place, _, face, _ = tree.find_nearest(Vector(point))
            return uv[tris[face, 0]] + slope[face] @ (np.array(place) - at[tris[face, 0]]), face
        index = s['index'].reshape(-1, 3).copy()
        more = []                # (sommet, son nouveau point d'image)
        for t, corners in enumerate(index):
            spots = grid @ s['at'][corners].astype(np.float64)
            true, faces = zip(*[under(p) for p in spots])
            true = np.array(true)
            wanted = seen_at(true)

            def gap(uvs):
                return np.abs(seen_at(grid @ uvs) - wanted).max()
            now = s['uv'][corners].astype(np.float64)
            least = gap(now)
            if least <= STAIN:
                continue
            best = now
            for k in range(len(spots)):
                for share in SHRINK:
                    tried = true[k] + share * (s['at'][corners] - spots[k]) @ slope[faces[k]].T
                    miss = gap(tried) + (1 - share) * .02
                    if miss < least and np.abs(tried - .5).max() < .5:
                        least, best = miss, tried
            if best is not now:
                fixed += 1
                first = len(s['at']) + len(more)
                more += list(zip(corners.tolist(), best))
                index[t] = np.arange(first, first + 3)
        if more:
            old = np.array([m[0] for m in more])
            s = dict(s, at=np.concatenate([s['at'], s['at'][old]]), normal=np.concatenate([s['normal'], s['normal'][old]]),
                     uv=np.concatenate([s['uv'], np.array([m[1] for m in more], np.float32)]))
            used, place = np.unique(index, return_inverse=True)
            s.update(at=s['at'][used], normal=s['normal'][used], uv=s['uv'][used], index=place.ravel().astype(np.uint32))
        out.append(s)
    return out, fixed


def small(name, kind, spec, pieces, about, picture):
    done, fixed = {}, []
    for pose, (key, _) in spec['poses'].items():
        places = about['repos'] if key == 'repos' else about['poses'][key]
        whole = posed(kind, pieces, places)
        form = alleger.seen(whole)
        for level, (goal, most) in zip(LEVELS, spec['levels']):
            alleger.MOST = most
            form = alleger.lighten(form, goal, KEEP + MORE.get(kind, []) if level == 'pres' else ())
            if alleger.triangles(form) > goal * 1.5:
                form = clumped(form, goal)
            clean, count = mended(form, whole, picture)
            fixed.append(count)
            done['_'.join(w for w in (name, pose, level) if w)] = coloured(clean, whole)
    print(name, 'triangles recollés :', fixed)
    return done


def main(boards, out, wanted):
    os.makedirs(out, exist_ok=True)
    for kind, spec in {**FOUR_LEGS, **SMALL}.items():
        for rank in (1, 2, 3):
            name = '%s_%d' % (kind, rank)
            if wanted and name not in wanted and kind not in wanted:
                continue
            path = glob.glob(os.path.join(boards, '*', spec['model'] % rank + '.glb'))[0]
            about, picture = card(path)
            pieces = alleger.load(path)
            alleger.MOST = .03
            done = four_legs(name, spec, pieces, out) if kind in FOUR_LEGS else small(name, kind, spec, pieces, about, picture)
            alleger.save(os.path.join(out, name + '.glb'), done)
            paint(name, picture, out)
            print(name, {k[len(name) + 1:]: alleger.triangles(s) for k, s in done.items()}, flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
