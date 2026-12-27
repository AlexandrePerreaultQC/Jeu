"""Atelier des propositions de modèles (rien ici n'entre dans le jeu) : formes, matières,
décor de studio et rendu Cycles. Repère de Blender : z en haut, -y devant, mètres."""
import math, random
import bpy
from mathutils import Matrix, Vector

_mats = {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()


def lin(c):
    return tuple(((int(c[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4))


def mat(color, rough=0.85, metal=0.0, glow=0.0, grain=0.16):
    key = (color, rough, metal, glow, grain)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new('m')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    base = lin(color)
    b.inputs['Base Color'].default_value = (*base, 1)
    if grain and not glow:
        tc = nt.nodes.new('ShaderNodeNewGeometry')
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 14.0
        noise.inputs['Detail'].default_value = 4.0
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[1].position = 0.65
        ramp.color_ramp.elements[0].color = (*(v * (1 - grain * 1.6) for v in base), 1)
        ramp.color_ramp.elements[1].color = (*(min(v * (1 + grain), 1) for v in base), 1)
        nt.links.new(tc.outputs['Position'], noise.inputs['Vector'])
        nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    if glow:
        b.inputs['Emission Color'].default_value = (*base, 1)
        b.inputs['Emission Strength'].default_value = glow
    _mats[key] = m
    return m


def obj(verts, faces, m, smooth=True):
    data = bpy.data.meshes.new('o')
    data.from_pydata([tuple(v) for v in verts], [], faces)
    data.update()
    if smooth:
        data.set_sharp_from_angle(angle=math.radians(48))
        for p in data.polygons:
            p.use_smooth = True
    data.materials.append(m)
    ob = bpy.data.objects.new('o', data)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def rings(path, m, seg=14, smooth=True, wave=0.0):
    """path : [(centre, rayon_x, rayon_y)] ; les anneaux sont perpendiculaires au trajet."""
    verts, faces = [], []
    pts = [Vector(p[0]) for p in path]
    n = len(path)
    for k, (_, rx, ry) in enumerate(path):
        d = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
        ref = Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((0, 0, 1))
        u = d.cross(ref).normalized()
        v = d.cross(u).normalized()
        if u.x < 0:
            u, v = -u, -v
        for j in range(seg):
            a = math.tau * j / seg
            r = 1 + (wave * math.sin(a * 7) if k == 0 else 0)
            verts.append(pts[k] + u * math.cos(a) * rx * r + v * math.sin(a) * ry * r)
    for k in range(n - 1):
        for j in range(seg):
            l = (j + 1) % seg
            faces.append((k * seg + j, k * seg + l, (k + 1) * seg + l, (k + 1) * seg + j))
    faces.append(tuple(range(seg))[::-1])
    faces.append(tuple((n - 1) * seg + j for j in range(seg)))
    ob = obj(verts, faces, m, smooth)
    ob.data.validate()
    return ob


def tube(a, b, ra, rb, m, seg=12, caps=True):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    if caps:
        return rings([(a - d * ra * 0.6, ra * 0.5, ra * 0.5), (a, ra, ra), (b, rb, rb), (b + d * rb * 0.6, rb * 0.5, rb * 0.5)], m, seg)
    return rings([(a, ra, ra), (b, rb, rb)], m, seg)


def ball(c, r, m, detail=3, smooth=True):
    if not isinstance(r, (tuple, list)):
        r = (r, r, r)
    t = (1 + 5 ** 0.5) / 2
    base = [Vector(v).normalized() for v in [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]]
    faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(detail - 1):
        mid, out = {}, []

        def half(i, j):
            k = (min(i, j), max(i, j))
            if k not in mid:
                mid[k] = len(base)
                base.append((base[i] + base[j]).normalized())
            return mid[k]
        for a, b, c_ in faces:
            x, y, z = half(a, b), half(b, c_), half(c_, a)
            out += [(a, x, z), (b, y, x), (c_, z, y), (x, y, z)]
        faces = out
    c = Vector(c)
    return obj([c + Vector((v.x * r[0], v.y * r[1], v.z * r[2])) for v in base], faces, m, smooth)


def box(c, half, m, bevel=0.015, rot=(0, 0, 0)):
    x, y, z = half
    vs = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    from mathutils import Euler
    ob = obj(vs, fs, m, False)
    ob.location = c
    ob.rotation_euler = Euler(rot)
    if bevel:
        md = ob.modifiers.new('b', 'BEVEL')
        md.width, md.segments = min(bevel, min(half) * 0.8), 2
    return ob


def cone(base, tip, r, m, seg=10, r2=0.001, smooth=True):
    return rings([(base, r, r), (tip, r2, r2)], m, seg, smooth)


def slab(pts, thick, m):
    """Plaque découpée : pts dans un même plan, extrudés le long de sa normale."""
    pts = [Vector(p) for p in pts]
    nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized() * thick * 0.5
    n = len(pts)
    vs = [p + nrm for p in pts] + [p - nrm for p in pts]
    fs = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]]
    fs += [(k, k + n, (k + 1) % n + n, (k + 1) % n) for k in range(n)]
    return obj(vs, fs, m, False)


def move(objs, offset, turn=0.0, scale=1.0):
    bpy.context.view_layer.update()
    mx = Matrix.Translation(offset) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Scale(scale, 4)
    for ob in objs:
        ob.matrix_world = mx @ ob.matrix_world


def made(fn, *args):
    before = set(bpy.context.scene.collection.objects)
    fn(*args)
    return [o for o in bpy.context.scene.collection.objects if o not in before]


def sun(direction, energy, color, angle=8):
    l = bpy.data.lights.new('s', 'SUN')
    l.energy, l.color, l.angle = energy, lin(color), math.radians(angle)
    ob = bpy.data.objects.new('s', l)
    ob.rotation_euler = Vector(direction).to_track_quat('Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(ob)


def point(at, energy, color, size=0.3):
    l = bpy.data.lights.new('p', 'POINT')
    l.energy, l.color, l.shadow_soft_size = energy, lin(color), size
    ob = bpy.data.objects.new('p', l)
    ob.location = at
    bpy.context.scene.collection.objects.link(ob)


def world(color, strength):
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*lin(color), 1)
    bg.inputs['Strength'].default_value = strength


def render(path, cam, target, size, lens=70, samples=20):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('c')
    c.lens = lens
    c.clip_end = 3000
    ob = bpy.data.objects.new('c', c)
    sc.collection.objects.link(ob)
    ob.location = cam
    ob.rotation_euler = (Vector(cam) - Vector(target)).to_track_quat('Z', 'Y').to_euler()
    sc.camera = ob
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = path
    sc.view_settings.view_transform = 'Standard'
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob)


def studio():
    world('9db4c0', 0.55)
    sun((-0.5, -0.8, 0.8), 2.6, 'fff0dc')
    sun((0.9, 0.3, 0.4), 1.2, '9fc4ff')
    sun((0.2, 1.0, 0.7), 1.6, 'd8ecff')
    obj([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)], mat('8a9aa0', 0.95, grain=0.05), False)
