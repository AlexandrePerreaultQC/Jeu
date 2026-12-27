"""Les autels de brume (src/view/powers/altar_view.gd) : le socle et son bassin, les dalles, et
cinq pierres levées par famille. python autels.py <dossier>
Cotes du jeu : y en haut, mètres, le milieu de l'autel à l'origine. Aucune image : la vue peint
la pierre (shaders/altar_stone.gdshader) d'après ce que porte chaque sommet : COLOR.g le creux,
COLOR.b l'usure des arêtes, UV.x le moment où la lueur l'atteint (0 à 1, un tour d'autel),
UV.y ce que les runes éclairent de la pierre autour d'elles (glTF retourne v : on écrit
1 - v). Les runes sont de minces bandes
posées sur la pierre taillée (matière « lueur »), au fond d'un sillon sombre."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import bmesh # après bpy, qui l'apporte
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from forme import *

OUT = os.path.abspath(sys.argv[1])
clear()
random.seed(41)
stone = matter('pierre', (0.3, 0.3, 0.3), (0.5, 0.5, 0.5))
glow = matter('lueur', (0.8, 0.9, 1.0), (1.0, 1.0, 1.0))

RING = 2.42             # rayon où se dressent les pierres (m)
COUNT = 5
UNDER = 0.42            # ce qui continue sous terre : rien ne flotte en pente
RUNE, GROOVE = 0.030, 0.062 # largeurs (m)
LIFT = {'lueur': 0.010, 'sillon': 0.005}
SPILL = 0.13            # portée de la lueur d'une rune sur la pierre (m)
SWEEP = 0.16            # part du tour que met une pierre à s'allumer, du pied à la pointe


def game(v):
    """Du repère de Blender à celui du jeu."""
    return Vector((v.x, v.z, -v.y))


# --- Taille de la pierre ------------------------------------------------------------------

def hewn(ob, tris, seed, lump=0.05, chip=0.018, voxel=0.038, angle=33):
    """Une forme lisse devient une pierre taillée : bosses, éclats, puis grandes facettes."""
    apply(ob, 'REMESH', mode='VOXEL', voxel_size=voxel)
    ob.data.update()
    shift = Vector((seed * 3.7, seed * 1.3, seed * 5.1))
    for v in ob.data.vertices:
        p = v.co + shift
        far = noise.noise(p * 1.7) * lump + noise.noise(p * 4.6) * lump * 0.45
        far -= max(noise.noise(p * 7.5) - 0.12, 0.0) * chip * 4.0
        v.co += v.normal * far
    ob.data.calc_loop_triangles()
    apply(ob, 'DECIMATE', ratio=min(1.0, tris / len(ob.data.loop_triangles)))
    paint(ob, stone)
    return soft(ob, angle)


def tree_of(ob):
    return BVHTree.FromPolygons([game(v.co) for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])


def strip(tree, points, wide, lift, front, matter_, taper=0.3):
    """Une bande posée sur la pierre le long de « points » [x, y], vue du devant (front : -1,
    vers le milieu) ou du dos (1). Là où la pierre manque, elle s'arrête."""
    def cast(p):
        hit = tree.ray_cast(Vector((p[0], p[1], front * 3.0)), Vector((0, 0, -front)))
        return None if hit[0] is None else hit[0] + hit[1] * lift
    path = [Vector(points[0])]
    for a, b in zip(points, points[1:]): # des pas courts : la bande épouse les facettes
        a, b = Vector(a), Vector(b)
        n = max(1, math.ceil((b - a).length / 0.07))
        path += [a.lerp(b, (k + 1) / n) for k in range(n)]
    verts, faces, last = [], [], False
    for k, p in enumerate(path):
        d = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        side = Vector((-d.y, d.x))
        t = k / max(len(path) - 1, 1)
        w = wide * 0.5 * (taper + (1.0 - taper) * min(1.0, 5.0 * min(t, 1.0 - t)))
        left, right = cast(p + side * w), cast(p - side * w)
        good = left is not None and right is not None and (left - right).length < wide * 2.5
        if good:
            verts += [left, right]
            if last:
                n = len(verts)
                quad = (n - 4, n - 3, n - 1, n - 2)
                a, b, c = verts[n - 4], verts[n - 3], verts[n - 1]
                faces.append(quad if (b - a).cross(c - a).z * front > 0 else quad[::-1]) # tournée vers qui regarde
        last = good
    if not faces:
        return None
    data = bpy.data.meshes.new('rune')
    data.from_pydata([vec(v) for v in verts], [], faces)
    ob = bpy.data.objects.new('rune', data)
    bpy.context.collection.objects.link(ob)
    return paint(ob, matter_)


def carve(ob, strokes, front):
    """Les runes d'une face : [sillons], [lueurs]."""
    tree = tree_of(ob)
    dark = [strip(tree, s, GROOVE, LIFT['sillon'], front, stone, 0.5) for s in strokes]
    lit = [strip(tree, s, RUNE, LIFT['lueur'], front, glow) for s in strokes]
    return [o for o in dark if o is not None], [o for o in lit if o is not None]


# --- Ce que portent les sommets -----------------------------------------------------------

def mark(ob, order, dark=None):
    """Écrit UV.x (order : place dans le jeu -> 0 à 1) et, au choix, un creux imposé."""
    data = ob.data
    while data.uv_layers:
        data.uv_layers.remove(data.uv_layers[0])
    uv = data.uv_layers.new(name='UVMap')
    for loop in data.loops:
        uv.data[loop.index].uv = (order(game(data.vertices[loop.vertex_index].co)), 1.0)
    color = data.color_attributes.new('creux', 'FLOAT_COLOR', 'POINT')
    for k in range(len(data.vertices)):
        color.data[k].color = (1.0, 1.0 if dark is None else dark, 0.5, 1.0)
    return ob


def wear(ob):
    """L'usure : 1 sur une arête saillante, 0 dans un creux."""
    data = ob.data
    total, count = [0.0] * len(data.vertices), [0] * len(data.vertices)
    for e in data.edges:
        a, b = (data.vertices[i] for i in e.vertices)
        d = (b.co - a.co).normalized()
        for v, way in ((a, d), (b, -d)):
            total[v.index] -= v.normal.dot(way)
            count[v.index] += 1
    return [min(1.0, max(0.0, 0.5 + 1.1 * t / max(n, 1))) for t, n in zip(total, count)]


def shade(stones, extras, floating):
    """Le creux de chaque sommet (occultation, sol compris), son usure et la lueur voisine."""
    bpy.ops.mesh.primitive_plane_add(size=30.0, location=(0, 0, -9.0 if floating else 0.0))
    ground = paint(bpy.context.object, stone)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 48
    scene.world = scene.world or bpy.data.worlds.new('w')
    scene.world.light_settings.distance = 0.9
    spots = [game(o.matrix_world @ v.co) for o in extras for v in o.data.vertices]
    near = BVHTree.FromPolygons([p for p in spots], [(k, min(k + 1, len(spots) - 1), min(k + 2, len(spots) - 1)) for k in range(0, len(spots) - 2, 2)]) if len(spots) > 3 else None
    for ob in stones:
        data = ob.data
        data.color_attributes.active_color = data.color_attributes['creux']
        only(ob)
        bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
        worn = wear(ob)
        for k, c in enumerate(data.color_attributes['creux'].data):
            c.color = (1.0, c.color[0], worn[k], 1.0)
        if near is None:
            continue
        uv = data.uv_layers[0].data
        for loop in data.loops:
            p = game(data.vertices[loop.vertex_index].co)
            hit = near.find_nearest(p)
            uv[loop.index].uv[1] = 1.0 - math.exp(-((hit[3] or 0.0) / SPILL) ** 2) if hit[0] is not None else 1.0
    bpy.data.objects.remove(ground)


things = []


def finish(name, stones, dark, lit, floating=False):
    shade(stones, lit, floating)
    for ob in dark + lit:
        for loop in ob.data.uv_layers[0].data:
            loop.uv[1] = 0.0
    ob = join(stones + dark + lit, name)
    ob.data.color_attributes.active_color = ob.data.color_attributes['creux']
    things.append(ob)
    ob.hide_render = True # les creux d'une pièce ne comptent pas ses voisines


def stand(obs, turn, lean=0.0):
    """Une pierre et ses runes, faites debout à l'origine, vont à leur place dans le cercle ;
    lean : penchée vers le dehors (rad)."""
    m = Matrix.Rotation(turn, 4, 'Z') @ Matrix.Translation(vec((0, 0, RING))) @ Matrix.Rotation(-lean, 4, 'X')
    for ob in obs:
        ob.data.transform(m)


def ring(name, make, turns, tris):
    """Un cercle de pierres. make(k) -> (forme, runes [[x, y]…], penchée, hauteur)."""
    stones, dark, lit = [], [], []
    for k, turn in enumerate(turns):
        shape, strokes, lean, tall = make(k)
        rock = hewn(shape, tris, k + 1 + len(things) * 7)
        grooves, runes = [], []
        for front in (-1, 1):
            a, b = carve(rock, strokes, front)
            grooves += a
            runes += b
        first = turn / math.tau % 1.0
        for ob in [rock] + grooves + runes:
            mark(ob, lambda p: min(1.0, first + SWEEP * max(p.y, 0.0) / tall), 0.10 if ob in grooves else None)
        stand([rock] + grooves + runes, turn, lean)
        stones.append(rock)
        dark += grooves
        lit += runes
    finish(name, stones, dark, lit)


# --- Les familles de pierres --------------------------------------------------------------

def even(shift=0.0):
    return [(k + shift) / COUNT * math.tau for k in range(COUNT)]


def plank(edge, deep, tall):
    """Une dalle dressée au contour « edge » [x, y], qui part d'un pied et revient à l'autre ;
    plus mince vers le haut."""
    points = [(edge[0][0], -UNDER)] + edge + [(edge[-1][0], -UNDER)]
    n = len(points)
    verts = [(x, y, z * deep * (1.0 - 0.45 * max(y, 0.0) / tall)) for z in (-1, 1) for x, y in points]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh('dalle_debout', verts, faces)


def wind(k):
    """Vent : des vagues dressées dont la crête se courbe, toutes dans le même sens."""
    tall = (2.60, 2.00, 2.35, 1.85, 2.20)[k]
    s = tall / 2.6
    back = [(0.36, 0.0), (0.27, 0.55), (0.20, 1.05), (0.24, 1.52), (0.42, 1.90), (0.70, 2.14), (1.02, 2.20)]
    crest = [(0.80, 2.48), (0.42, 2.60), (0.02, 2.44), (-0.28, 2.02), (-0.42, 1.45), (-0.45, 0.80), (-0.40, 0.0)]
    edge = [(x * s - 0.06, y * s) for x, y in back + crest]
    flow = [[(-0.20, 0.98), (-0.20, 1.42), (-0.08, 1.88), (0.18, 2.18), (0.50, 2.30), (0.76, 2.28)],
            [(0.02, 0.98), (0.02, 1.40), (0.12, 1.76), (0.34, 2.02)]]
    curl = [(-0.05 + math.cos(a) * r, 0.52 + math.sin(a) * r) for a, r in [(1.25 + 0.60 * i, 0.215 - 0.0145 * i) for i in range(14)]]
    return plank(edge, 0.135, tall), [[(x * s - 0.06, y * s) for x, y in line] for line in flow + [curl]], 0.07, tall


def feather(k):
    """Aile : une dalle dressée dont le bord s'étage en plumes ; elles s'ouvrent vers le dehors."""
    side = (1, 1, 1, -1, -1)[k]
    tall = (2.60, 2.05, 1.62, 1.62, 2.05)[k]
    s = tall / 2.6
    if k == 0: # celle du fond : une plume droite, les deux bords étagés
        half = [(0.20, 0.0), (0.26, 0.55), (0.52, 1.02), (0.27, 1.10), (0.46, 1.58), (0.22, 1.66), (0.32, 2.10), (0.0, 2.62)]
        edge = half + [(-x, y) for x, y in reversed(half[:-1])]
    else:
        edge = [(0.20, 0.0), (0.27, 0.50), (0.66, 0.92), (0.34, 1.02), (0.68, 1.42), (0.32, 1.54), (0.60, 1.92), (0.27, 2.06),
                (0.40, 2.60), (0.02, 2.16), (-0.16, 1.50), (-0.22, 0.70), (-0.20, 0.0)]
    edge = [(x * s * side, y * s) for x, y in edge]
    if side < 0:
        edge.reverse()
    quill = [(0.03, 0.30), (0.05, 0.9), (0.06, 1.5), (0.10, 2.0), (0.26, 2.40)] if k else [(0, 0.30), (0, 1.2), (0, 2.42)]
    barbs = [[(0.05, 0.52), (0.18, 0.72), (0.48, 0.90)], [(0.06, 0.98), (0.20, 1.20), (0.52, 1.38)], [(0.07, 1.46), (0.20, 1.68), (0.46, 1.86)]] if k else \
        [[(0.0, y), (q * 0.13, y + 0.16), (q * w, y + 0.30)] for y, w in ((0.64, 0.38), (1.20, 0.33), (1.70, 0.23)) for q in (-1, 1)]
    strokes = [[(x * s * side, y * s) for x, y in line] for line in [quill] + barbs]
    return plank(edge, 0.115, tall), strokes, 0.13, tall


def claw(k):
    """Braise : des griffes de basalte qui se referment sur le foyer, fendues par le feu."""
    tall = (2.45, 1.90, 2.20, 1.75, 2.05)[k]
    rand = random.Random(90 + k)
    reach = lambda t: 0.26 * math.sin(t * 2.2) - 0.78 * t ** 2.6 # dehors, puis vers le milieu
    rings = [[-UNDER, 0.33, 0.29, 0, 0.0]] + [[tall * (t - 0.10 * t ** 4), 0.31 * (1.0 - t) ** 0.75 + 0.012, 0.28 * (1.0 - t) ** 0.70 + 0.012,
             0.05 * math.sin(t * 5.0 + k), reach(t)] for t in [i / 12 for i in range(13)]]
    x, crack = 0.0, []
    for i in range(12):
        t = 0.07 + 0.70 * i / 11
        x = max(-1.0, min(1.0, x * 0.4 + rand.uniform(-0.55, 0.55))) * (1 if i % 2 else -1)
        crack.append((x * 0.19 * (1.0 - t), tall * t * 0.96))
    strokes = [crack]
    for i in (2, 4, 6, 8):
        q = 1 if rand.random() > 0.5 else -1
        a = crack[i]
        strokes.append([a, (a[0] + q * 0.07, a[1] + 0.07), (a[0] + q * 0.10, a[1] + 0.17), (a[0] + q * 0.19, a[1] + 0.21)])
    return loft(rings, 9), strokes, 0.0, tall


def ear(k):
    """Oreille : deux grandes pointes au fond, trois plus basses, au creux marqué de chevrons."""
    tall = (2.30, 1.55, 1.25, 1.55, 2.30)[k]
    tip = (0.10, 0.04, 0.0, -0.04, -0.10)[k]
    half = lambda t: 0.40 * (1.0 - t) ** 0.72 * (1.0 + 0.32 * math.sin(t * 2.6)) + 0.015
    centre = lambda t: tip * t ** 1.6 * 2.0
    rings = [[-UNDER, 0.36, 0.20, 0, 0]] + [[tall * t, half(t), 0.175 * (1.0 - 0.75 * t), centre(t), 0.03 * t] for t in [i / 11 for i in range(12)]]
    def nested(share, a, b):
        left = [(centre(t) - half(t) * share, tall * t) for t in [a + (b - a) * i / 5 for i in range(6)]]
        right = [(centre(t) + half(t) * share, tall * t) for t in [b - (b - a) * i / 5 for i in range(6)]]
        return left + [(centre(b + 0.10), tall * (b + 0.10))] + right
    return loft(rings, 14), [nested(0.60, 0.16, 0.70), nested(0.26, 0.20, 0.44)], 0.05, tall


ring('autel_vent', wind, even(), 420)
ring('autel_aile', feather, even(), 460)
ring('autel_braise', claw, even(), 380)
ring('autel_oreille', ear, [math.radians(a) for a in (152, 78, 0.01, -78, -152)], 400)

# --- Le socle et son bassin ---------------------------------------------------------------
SIDES = 7
rows = [(-UNDER, 0.42), (0.04, 0.46), (0.16, 0.40), (0.34, 0.285), (0.56, 0.275), (0.70, 0.36), (0.80, 0.485), (0.93, 0.50), (0.94, 0.41), (0.84, 0.35), (0.79, 0.20)]
verts = [(math.cos(math.tau * k / SIDES) * r, y, math.sin(math.tau * k / SIDES) * r) for y, r in rows for k in range(SIDES)]
faces = [(a * SIDES + k, a * SIDES + (k + 1) % SIDES, (a + 1) * SIDES + (k + 1) % SIDES, (a + 1) * SIDES + k) for a in range(len(rows) - 1) for k in range(SIDES)]
faces += [tuple(range(SIDES)), tuple((len(rows) - 1) * SIDES + k for k in range(SIDES))]
plinth = hewn(mesh('socle', verts, faces), 620, 77, 0.022, 0.012, 0.028, 30)
tree = BVHTree.FromPolygons([game(v.co) for v in plinth.data.vertices], [tuple(p.vertices) for p in plinth.data.polygons])


def around(lines, wide, lift, matter_):
    """Des traits [[angle, hauteur]…] gravés tout autour du socle."""
    out = []
    for line in lines:
        verts, faces = [], []
        steps = [(a[0] + (b[0] - a[0]) * i / 4, a[1] + (b[1] - a[1]) * i / 4) for a, b in zip(line, line[1:]) for i in range(4)] + [line[-1]]
        for k, (a, y) in enumerate(steps):
            n = steps[min(k + 1, len(steps) - 1)]
            m = steps[max(k - 1, 0)]
            da, dy = (n[0] - m[0]) * 0.42, n[1] - m[1]
            size = max(math.hypot(da, dy), 0.0001)
            for s in (-1, 1):
                q, h = a - s * dy / size * wide * 0.5 / 0.42, y + s * da / size * wide * 0.5
                way = Vector((math.cos(q), 0, math.sin(q)))
                hit = tree.ray_cast(way * 2.0 + Vector((0, h, 0)), -way)
                verts.append((hit[0] + hit[1] * lift) if hit[0] is not None else way * 0.45 + Vector((0, h, 0)))
            if k:
                n = len(verts)
                faces.append((n - 4, n - 3, n - 1, n - 2))
        data = bpy.data.meshes.new('rune')
        data.from_pydata([vec(v) for v in verts], [], faces)
        ob = bpy.data.objects.new('rune', data)
        bpy.context.collection.objects.link(ob)
        only(ob)
        out.append(paint(ob, matter_))
    return out


# Une frise au bord du bassin : une vague continue ; des traits au pied.
wave = [[(math.tau * (k + i / 6) / 9, 0.865 + 0.030 * math.sin(math.tau * i / 6)) for i in range(7)] for k in range(9)]
ticks = [[(math.tau * (k + 0.5) / 14, 0.36), (math.tau * (k + 0.5) / 14 + 0.10, 0.50)] for k in range(14)]
dark = around(wave + ticks, 0.046, 0.004, stone)
lit = around(wave + ticks, 0.022, 0.008, glow)
for ob in [plinth] + dark + lit:
    mark(ob, lambda p: 0.0, 0.10 if ob in dark else None)
finish('autel_socle', [plinth], dark, lit)


# --- Le médaillon qui flotte au-dessus : un disque de pierre, l'emblème est posé dessus --------
DISC = 0.52
rim = 18
verts = [(math.cos(math.tau * k / rim) * r, math.sin(math.tau * k / rim) * r, z) for z, r in ((-0.050, DISC * 0.93), (-0.022, DISC), (0.022, DISC), (0.050, DISC * 0.93)) for k in range(rim)]
faces = [(a * rim + k, a * rim + (k + 1) % rim, (a + 1) * rim + (k + 1) % rim, (a + 1) * rim + k) for a in range(3) for k in range(rim)]
faces += [tuple(range(rim)), tuple(3 * rim + k for k in range(rim))]
disc = hewn(mesh('medaillon', verts, faces), 420, 31, 0.012, 0.010, 0.020, 28)
hoop = [[(math.cos(a) * 0.425, math.sin(a) * 0.425) for a in [math.tau * (k + i / 5 * 0.86) / 6 for i in range(6)]] for k in range(6)]
dark, lit = [], []
for front in (-1, 1):
    a, b = carve(disc, hoop, front)
    dark += a
    lit += b
for ob in [disc] + dark + lit:
    mark(ob, lambda p: 0.0, 0.10 if ob in dark else None)
finish('autel_medaillon', [disc], dark, lit, True)


# --- Les dalles, et le cercle de lumière entre elles ----------------------------------------
def slab(r0, r1, a0, a1, rand):
    """Une dalle entre deux rayons et deux angles, au contour irrégulier, un peu de travers."""
    n = max(2, round((a1 - a0) * r1 / 0.45))
    inner = [(r0, a0 + (a1 - a0) * i / (n - 1)) for i in range(n)]
    outer = [(r1, a1 + (a0 - a1) * i / n) for i in range(n + 1)]
    bm = bmesh.new()
    top = 0.040 + rand.uniform(-0.010, 0.014)
    tilt = (rand.uniform(-0.03, 0.03), rand.uniform(-0.03, 0.03))
    middle = ((r0 + r1) * 0.5 * math.sin((a0 + a1) * 0.5), (r0 + r1) * 0.5 * math.cos((a0 + a1) * 0.5))
    points = []
    for r, a in inner + outer:
        x, z = r * math.sin(a) + rand.uniform(-0.028, 0.028), r * math.cos(a) + rand.uniform(-0.028, 0.028)
        points.append((x, top + (x - middle[0]) * tilt[0] + (z - middle[1]) * tilt[1], z))
    face = bm.faces.new([bm.verts.new(vec(p)) for p in points])
    down = bmesh.ops.extrude_face_region(bm, geom=[face])
    for v in down['geom']:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z = -0.16
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rim = [e for e in bm.edges if all(v.co.z > -0.1 for v in e.verts)]
    bmesh.ops.bevel(bm, geom=rim, offset=0.022, segments=1, affect='EDGES')
    data = bpy.data.meshes.new('dalle')
    bm.to_mesh(data)
    bm.free()
    ob = bpy.data.objects.new('dalle', data)
    bpy.context.collection.objects.link(ob)
    return ob


rand = random.Random(12)
slabs = []
for r0, r1, count, kept in ((0.54, 1.10, 6, 1.0), (1.27, 1.86, 10, 1.0), (1.93, 2.62, 13, 0.62)):
    cuts = [math.tau * (k + rand.uniform(-0.16, 0.16)) / count for k in range(count)]
    for k in range(count):
        a0, a1 = cuts[k], cuts[(k + 1) % count] + (math.tau if k == count - 1 else 0.0)
        gap = 0.028 / ((r0 + r1) * 0.5)
        if rand.random() < kept:
            slabs.append(slab(r0 + rand.uniform(0, 0.03), r1 + rand.uniform(-0.05, 0.06 if kept < 1.0 else 0.0), a0 + gap, a1 - gap, rand))
floor = join(slabs, 'dalles')
paint(floor, stone)
soft(floor, 30)


def arc(r, wide, y, matter_, a0=0.0, a1=math.tau, steps=60):
    verts = [((r + s * wide * 0.5) * math.sin(a), y, (r + s * wide * 0.5) * math.cos(a)) for i in range(steps + 1) for a in [a0 + (a1 - a0) * i / steps] for s in (-1, 1)]
    faces = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(steps)]
    data = bpy.data.meshes.new('cercle')
    data.from_pydata([vec(v) for v in verts], [], faces)
    ob = bpy.data.objects.new('cercle', data)
    bpy.context.collection.objects.link(ob)
    return paint(ob, matter_)


turn = lambda p: (math.atan2(p.x, p.z) / math.tau) % 1.0
bed = arc(1.185, 0.17, 0.018, stone)
circle = [arc(1.185, 0.036, 0.026, glow)] + [arc(1.185, 0.085, 0.024, glow, a - 0.022, a + 0.022, 2) for a in [math.tau * k / 25 for k in range(25)]]


def laid(ob, dark_=None):
    """L'heure de chaque sommet le long du cercle, par triangle entier : pas de saut à minuit."""
    mark(ob, turn, dark_)
    uv = ob.data.uv_layers[0].data
    for face in ob.data.polygons:
        around_ = [uv[i].uv[0] for i in face.loop_indices]
        if max(around_) - min(around_) > 0.5:
            for i in face.loop_indices:
                if uv[i].uv[0] < 0.5:
                    uv[i].uv[0] = 1.0
    return ob


laid(floor)
laid(bed, 0.10)
for ob in circle:
    laid(ob)
finish('autel_dalles', [floor], [bed], circle)

total = 0
for ob in things:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
only(*things)
bpy.ops.export_scene.gltf(filepath=OUT + '/autels.glb', use_selection=True, export_materials='EXPORT', export_apply=True,
                          export_animations=False, export_vertex_color='ACTIVE')
