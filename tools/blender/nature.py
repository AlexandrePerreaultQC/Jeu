"""L'herbe rase du sol (ground_details.gd). python nature.py <dossier>
Les arbres, les rochers, les buissons et les cultures viennent de tools/concepts/ia/nature (docs/modeles.md)."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *

OUT = os.path.abspath(sys.argv[1])
clear()
KIND = {'herbe': bpy.data.materials.new('herbe')}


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
        if k % 3: # deux brins sur trois : un simple triangle, l'œil ne voit que la masse
            s.quad([tuple(foot - side), tuple(foot + side), tuple(foot + Vector((0, h * 0.9, 0)) + lean * 0.7)], [(0, 0), (1, 0), (0.5, 1)], 'herbe')
            continue
        mid, top = foot + Vector((0, h * 0.55, 0)) + lean * 0.3, foot + Vector((0, h, 0)) + lean
        s.quad([tuple(foot - side), tuple(foot + side), tuple(mid + side * 0.75), tuple(mid - side * 0.75)], [(0, 0), (1, 0), (1, 0.55), (0, 0.55)], 'herbe')
        s.quad([tuple(mid - side * 0.75), tuple(mid + side * 0.75), tuple(top)], [(0, 0.55), (1, 0.55), (0.5, 1)], 'herbe')
    made.append(s.build(name))


grass('herbe', 4, 24, 0.66, 0.25)
for ob in made:
    ob.data.calc_loop_triangles()
    print(ob.name, len(ob.data.loop_triangles))
export(made, OUT + '/nature.glb')
