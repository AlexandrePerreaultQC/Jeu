"""Arbres, rochers, buissons et herbe du style texturé. python nature.py <dossier>
Matières (noms lus par le jeu) : ecorce (texture qui se répète), feuilles et aiguilles
(cartes découpées), roche (peinte)."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *

OUT = os.path.abspath(sys.argv[1])
clear()
KIND = {}
for name in ('ecorce', 'feuilles', 'aiguilles', 'herbe', 'roche'):
    KIND[name] = bpy.data.materials.new(name)


class Sheet:
    """Maille écrite point par point, avec ses coordonnées de texture."""

    def __init__(self):
        self.v, self.f, self.uv, self.m = [], [], [], []

    def quad(self, points, uvs, kind):
        k = len(self.v)
        self.v += points
        self.f.append(tuple(range(k, k + len(points))))
        self.uv += uvs
        self.m.append(kind)

    def tube(self, path, seg=7, turns=2.0, seed=0, stretch=2.2):
        """Tronc ou branche : path = [(point, rayon)]."""
        rng = random.Random(seed)
        bump = [rng.uniform(0.86, 1.14) for _ in range(seg)]
        rings, along, far = [], [0.0], 0.0
        for k, (p, r) in enumerate(path):
            a = Vector(path[max(k - 1, 0)][0])
            b = Vector(path[min(k + 1, len(path) - 1)][0])
            d = (b - a).normalized()
            x = d.cross(Vector((0.02, 0.1, 1))).normalized()
            z = x.cross(d)
            rings.append([tuple(Vector(p) + (x * math.cos(math.tau * j / seg) + z * math.sin(math.tau * j / seg)) * r * bump[j % seg]) for j in range(seg + 1)])
            if k:
                far += (Vector(p) - Vector(path[k - 1][0])).length
                along.append(far)
        for k in range(len(rings) - 1):
            for j in range(seg):
                u0, u1 = turns * j / seg, turns * (j + 1) / seg
                self.quad([rings[k][j], rings[k][j + 1], rings[k + 1][j + 1], rings[k + 1][j]],
                          [(u0, along[k] / stretch), (u1, along[k] / stretch), (u1, along[k + 1] / stretch), (u0, along[k + 1] / stretch)], 'ecorce')

    def card(self, at, right, up, w, h, kind, bend=None):
        """Carte de feuillage : pied au point at ; bend plie son bout."""
        at, right, up = Vector(at), Vector(right).normalized() * w * 0.5, Vector(up).normalized() * h
        a, b = at - right, at + right
        if bend is None:
            self.quad([tuple(a), tuple(b), tuple(b + up), tuple(a + up)], [(0, 0), (1, 0), (1, 1), (0, 1)], kind)
            return
        half = up * 0.5 + Vector(bend) * 0.25
        tip = up + Vector(bend)
        self.quad([tuple(a), tuple(b), tuple(b + half), tuple(a + half)], [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], kind)
        self.quad([tuple(a + half), tuple(b + half), tuple(b + tip), tuple(a + tip)], [(0, 0.5), (1, 0.5), (1, 1), (0, 1)], kind)

    def build(self, name):
        data = bpy.data.meshes.new(name)
        data.from_pydata([vec(p) for p in self.v], [], self.f)
        layer = data.uv_layers.new(name='UVMap')
        k = 0
        for poly in data.polygons:
            for loop in poly.loop_indices:
                layer.data[loop].uv = self.uv[data.loops[loop].vertex_index]
        for kind in dict.fromkeys(self.m):
            data.materials.append(KIND[kind])
        names = [m.name for m in data.materials]
        for poly, kind in zip(data.polygons, self.m):
            poly.material_index = names.index(kind)
        ob = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(ob)
        only(ob)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.remove_doubles(threshold=0.0005, use_sharp_edge_from_normals=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.ops.object.shade_smooth()
        return ob


made = []


def pine(name, seed, tall):
    rng = random.Random(seed)
    s = Sheet()
    lean = [(rng.uniform(-0.10, 0.10), rng.uniform(-0.10, 0.10)) for _ in range(6)]
    path = [((0, -0.3, 0), 0.40), ((0, 0.25, 0), 0.27)]
    for k in range(1, 6):
        y = tall * k / 5.0
        path.append(((lean[k][0] * k * 0.3, y, lean[k][1] * k * 0.3), 0.25 * (1 - k / 5.2)))
    s.tube(path, 7, 2.0, seed)
    y = 1.7
    turn = 0.0
    while y < tall - 0.2:
        up = (y - 1.7) / (tall - 1.7)
        long = 2.65 * (1.0 - up) ** 0.8 + 0.35
        count = 7 if up < 0.6 else 5
        turn += 0.7
        for k in range(count):
            a = turn + math.tau * k / count + rng.uniform(-0.2, 0.2)
            out = Vector((math.cos(a), 0, math.sin(a)))
            side = Vector((-math.sin(a), 0, math.cos(a)))
            l = long * rng.uniform(0.82, 1.15)
            rise = 0.18 + up * 0.5
            foot = out * 0.05 + Vector((0, y + rng.uniform(-0.12, 0.12), 0))
            s.card(foot, side + Vector((0, rng.uniform(-0.3, 0.3), 0)), out + Vector((0, rise, 0)), l * 0.62, l, 'aiguilles', (0, -l * (0.30 + 0.22 * (1 - up)), 0))
        y += 0.46 - 0.14 * up
    for k in range(3):
        a = k * 1.05
        s.card((0, tall - 0.55, 0), (math.cos(a), 0, math.sin(a)), (0, 1, 0), 0.55, 1.15, 'aiguilles')
    made.append(s.build(name))


def oak(name, seed):
    rng = random.Random(seed)
    s = Sheet()
    s.tube([((0, -0.3, 0), 0.55), ((0.02, 0.3, 0), 0.36), ((0.08, 1.3, 0.03), 0.29), ((0.0, 2.4, 0.06), 0.26), ((0.12, 3.5, 0), 0.20), ((0.2, 4.8, 0.05), 0.08)], 8, 2.0, seed)
    for k in range(5): # racines
        a = k * 1.27 + 0.3
        s.tube([((math.cos(a) * 0.15, 0.42, math.sin(a) * 0.15), 0.16), ((math.cos(a) * 0.55, 0.06, math.sin(a) * 0.55), 0.10), ((math.cos(a) * 0.95, -0.12, math.sin(a) * 0.95), 0.05)], 5, 1.0, k)
    masses = [((0.1, 5.3, 0.0), 1.7)]
    for k in range(7):
        a = k * 2.4 + rng.uniform(-0.2, 0.2)
        y = 2.5 + k * 0.30
        l = 2.1 - k * 0.10
        end = (math.cos(a) * l, y + 1.0 + rng.uniform(0, 0.4), math.sin(a) * l)
        mid = (math.cos(a) * l * 0.5, y + 0.35, math.sin(a) * l * 0.5)
        s.tube([((0.03, y - 0.1, 0.03), 0.13), (mid, 0.09), (end, 0.035)], 5, 1.0, k + 9)
        masses.append((end, 1.15 + rng.uniform(-0.1, 0.2)))
    for centre, r in masses:
        for k in range(int(20 * r * r)):
            d = Vector((rng.gauss(0, 1), rng.gauss(0.15, 1), rng.gauss(0, 1))).normalized()
            p = Vector(centre) + Vector((d.x * r, d.y * r * 0.72, d.z * r)) * rng.uniform(0.62, 1.0)
            side = d.cross(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))).normalized()
            up = side.cross(d + Vector((rng.uniform(-.9, .9), rng.uniform(-.9, .9), rng.uniform(-.9, .9)))).normalized()
            size = rng.uniform(0.85, 1.25)
            s.card(p - up * size * 0.5, side, up, size, size, 'feuilles')
    made.append(s.build(name))


def bush(name, seed):
    rng = random.Random(seed)
    s = Sheet()
    for centre, r in [((0, 0.85, 0), 1.25), ((0.75, 0.6, 0.5), 0.85), ((-0.8, 0.65, 0.35), 0.85), ((0.1, 0.6, -0.85), 0.85), ((-0.1, 1.5, 0.05), 0.7)]:
        for k in range(int(26 * r * r) + 6):
            d = Vector((rng.gauss(0, 1), rng.gauss(0.2, 1), rng.gauss(0, 1))).normalized()
            p = Vector(centre) + Vector((d.x * r, d.y * r * 0.9, d.z * r)) * rng.uniform(0.6, 1.0)
            side = d.cross(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))).normalized()
            up = side.cross(d).normalized()
            size = rng.uniform(0.65, 0.95)
            s.card(p - up * size * 0.5, side, up, size, size, 'feuilles')
    made.append(s.build(name))


def grass(name, seed, count, spread, tall):
    """Une touffe de vrais brins : deux étages, courbés, larges de deux centimètres."""
    rng = random.Random(seed)
    s = Sheet()
    for k in range(count):
        a, d = k * 2.4, spread * math.sqrt((k + 0.5) / count)
        foot = Vector((math.cos(a) * d, -0.03, math.sin(a) * d))
        turn, h = rng.uniform(0, math.tau), tall * rng.uniform(0.6, 1.25)
        side = Vector((math.cos(turn), 0, math.sin(turn))) * rng.uniform(0.010, 0.016)
        lean = Vector((-side.z, 0, side.x)).normalized() * h * rng.uniform(0.15, 0.55)
        mid, top = foot + Vector((0, h * 0.55, 0)) + lean * 0.3, foot + Vector((0, h, 0)) + lean
        s.quad([tuple(foot - side), tuple(foot + side), tuple(mid + side * 0.75), tuple(mid - side * 0.75)], [(0, 0), (1, 0), (1, 0.55), (0, 0.55)], 'herbe')
        s.quad([tuple(mid - side * 0.75), tuple(mid + side * 0.75), tuple(top)], [(0, 0.55), (1, 0.55), (0.5, 1)], 'herbe')
    made.append(s.build(name))


pine('sapin', 3, 8.4)
oak('chene', 5)
bush('buisson', 8)
grass('herbe', 4, 26, 0.62, 0.25)

# --- Rocher : une boule bosselée par le bruit, facettes douces, mousse dessus. ---
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
stone = matter('pierre', C(104, 104, 100), C(156, 152, 142), 2.4, fine=26, grain=0.4, ao=1.2)
t = stone.node_tree
n, link = t.nodes, t.links.new
geo = n.new('ShaderNodeNewGeometry')
split = n.new('ShaderNodeSeparateXYZ')
link(geo.outputs['Normal'], split.inputs[0])
blot = n.new('ShaderNodeTexNoise')
blot.inputs['Scale'].default_value = 4.0
add = n.new('ShaderNodeMath'); add.operation = 'ADD'
link(split.outputs['Z'], add.inputs[0]); link(blot.outputs[0], add.inputs[1])
step = n.new('ShaderNodeMath'); step.operation = 'GREATER_THAN'; step.inputs[1].default_value = 1.45
link(add.outputs[0], step.inputs[0])
moss = n.new('ShaderNodeMix'); moss.data_type = 'RGBA'
moss.inputs['B'].default_value = (*C(92, 108, 52), 1)
ramp = next(k for k in n if k.type == 'VALTORGB')
scale = next(k for k in n if k.type == 'VECT_MATH')
link(step.outputs[0], moss.inputs['Factor'])
link(ramp.outputs[0], moss.inputs['A'])
link(moss.outputs['Result'], scale.inputs[0])


def rock(at, r, seed):
    ob = ball((0, 0, 0), (1, 1, 1), detail=5)
    for kind, size, force in (('VORONOI', 0.8, 0.26), ('CLOUDS', 0.35, 0.10)):
        tex = bpy.data.textures.new('b%d' % seed, kind)
        tex.noise_scale = size
        only(ob)
        m = ob.modifiers.new('m', 'DISPLACE')
        m.texture, m.strength, m.mid_level = tex, force, 0.5
        ob.location = (seed * 3.1, seed, 0)
        m.texture_coords = 'GLOBAL'
        bpy.context.view_layer.update()
        bpy.ops.object.modifier_apply(modifier='m')
        ob.location = (0, 0, 0)
    ob.data.transform(Matrix.Translation(vec(at)) @ Matrix.Diagonal((r[0], r[2], r[1], 1)))
    apply(ob, 'DECIMATE', ratio=0.04)
    return ob


stones = join([rock((0, 0.45, 0), (1.55, 1.15, 1.25), 1), rock((1.25, 0.15, 0.55), (0.75, 0.60, 0.70), 2)], 'rocher')
paint(stones, stone)
soft(stones, 38)
unwrap([stones])
bake([stones], 512, OUT + '/rocher.png')
stones.data.materials.clear()
stones.data.materials.append(KIND['roche'])
made.append(stones)
for ob in made:
    ob.data.calc_loop_triangles()
    print(ob.name, len(ob.data.loop_triangles))
export(made, OUT + '/nature.glb')
