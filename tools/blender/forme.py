"""Outils communs des modèles faits dans Blender : formes simples fondues ensemble, puis
allégées. Les cotes sont celles du jeu (y en haut, -z devant, mètres)."""
import math, random
import bpy
from mathutils import Euler, Matrix, Vector


ALONE = True # les creux d'une pièce ne comptent pas ses voisines, rangées au même endroit


def vec(p):
    """Du repère du jeu à celui de Blender (z en haut)."""
    return Vector((p[0], -p[2], p[1]))


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh(name, verts, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata([vec(v) for v in verts], [], faces)
    data.validate()
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    only(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    return ob


def only(*obs):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def loft(rings, seg=18, wave=0.0, waves=9):
    """rings : [y, demi-largeur, demi-profondeur, x, z], de bas en haut."""
    verts, faces = [], []
    for k, (y, rx, rz, x, z) in enumerate(rings):
        for j in range(seg):
            a = math.tau * j / seg
            r = 1.0 + (wave * math.sin(a * waves) if k == 0 else wave * 0.4 * math.sin(a * waves) if k == 1 else 0.0)
            verts.append((x + math.cos(a) * rx * r, y, z + math.sin(a) * rz * r))
    n = len(rings)
    for k in range(n - 1):
        for j in range(seg):
            l = (j + 1) % seg
            faces.append((k * seg + j, k * seg + l, (k + 1) * seg + l, (k + 1) * seg + j))
    faces.append(tuple(range(seg)))
    faces.append(tuple((n - 1) * seg + j for j in range(seg)))
    return mesh('loft', verts, faces)


def ball(at, r, turn=(0, 0, 0), detail=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=detail, radius=1.0)
    ob = bpy.context.object
    m = Matrix.Translation(vec(at)) @ Euler((turn[0], -turn[2], turn[1])).to_matrix().to_4x4() \
        @ Matrix.Diagonal((r[0], r[2], r[1], 1.0))
    ob.data.transform(m)
    return ob


def box(at, half, bevel=0.02, turn=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=2.0)
    ob = bpy.context.object
    ob.data.transform(Matrix.Diagonal((half[0], half[2], half[1], 1.0)))
    if bevel > 0:
        m = ob.modifiers.new('b', 'BEVEL')
        m.width, m.segments = bevel, 2
        bpy.ops.object.modifier_apply(modifier='b')
    ob.data.transform(Matrix.Translation(vec(at)) @ Euler((turn[0], -turn[2], turn[1])).to_matrix().to_4x4())
    return ob


def spike(foot, tip, r, seg=4):
    """Mèche : un cône fin du pied à la pointe."""
    a, b = Vector(foot), Vector(tip)
    d = (b - a).normalized()
    side = d.cross(Vector((0.3, 0.9, 0.2))).normalized()
    up = d.cross(side)
    verts = [tuple(a + (side * math.cos(math.tau * k / seg) + up * math.sin(math.tau * k / seg)) * r) for k in range(seg)]
    verts.append(tuple(b))
    faces = [(k, (k + 1) % seg, seg) for k in range(seg)] + [tuple(range(seg))]
    return mesh('meche', verts, faces)


def mix(a, b, f):
    return [x + (y - x) * f for x, y in zip(a, b)]


def chain(points, steps=4, detail=2):
    """Suite de boules serrées ; points : [x, y, z, rx, ry, rz]."""
    return [ball(p[:3], p[3:], detail=detail) for a, b in zip(points, points[1:]) for k in range(steps) for p in [mix(a, b, k / steps)]] + [ball(points[-1][:3], points[-1][3:], detail=detail)]


def join(obs, name):
    only(*obs)
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.object
    ob.name = name
    return ob


def apply(ob, kind, **values):
    only(ob)
    m = ob.modifiers.new('m', kind)
    for key, value in values.items():
        setattr(m, key, value)
    bpy.ops.object.modifier_apply(modifier='m')


def fuse(obs, tris, voxel=0.012, smooth=3, cut=None):
    """Fond des formes en une seule peau, l'adoucit, l'allège à tris triangles."""
    ob = join(obs, 'fondu')
    if cut is not None:
        apply(ob, 'REMESH', mode='VOXEL', voxel_size=voxel)
        only(ob)
        m = ob.modifiers.new('m', 'BOOLEAN')
        m.operation, m.object, m.solver = 'DIFFERENCE', cut, 'EXACT'
        bpy.ops.object.modifier_apply(modifier='m')
        bpy.data.objects.remove(cut)
    apply(ob, 'REMESH', mode='VOXEL', voxel_size=voxel)
    if smooth:
        apply(ob, 'SMOOTH', factor=0.5, iterations=smooth)
    ob.data.calc_loop_triangles()
    apply(ob, 'DECIMATE', ratio=min(1.0, tris / max(len(ob.data.loop_triangles), 1)))
    return ob


def paint(ob, material):
    ob.data.materials.clear()
    ob.data.materials.append(material)
    return ob


def soft(ob, angle=50):
    only(ob)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return ob


def matter(name, low, high, scale=30.0, stretch=(1, 1, 1), weave=0.0, fine=140.0, grain=0.25, ao=1.2, belly=None):
    """Couleur peinte par code : taches larges, grain, trame de tissu, creux assombris.
    belly : (bas, haut, force) éclaircit la matière sous une hauteur, comme un ventre."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    n, link = t.nodes, t.links.new
    n.clear()
    out = n.new('ShaderNodeOutputMaterial')
    emit = n.new('ShaderNodeEmission')
    link(emit.outputs[0], out.inputs[0])
    coord = n.new('ShaderNodeTexCoord')
    place = n.new('ShaderNodeMapping')
    place.inputs['Scale'].default_value = stretch
    link(coord.outputs['Object'], place.inputs[0])

    def noise(size, detail):
        k = n.new('ShaderNodeTexNoise')
        k.inputs['Scale'].default_value = size
        k.inputs['Detail'].default_value = detail
        link(place.outputs[0], k.inputs['Vector'])
        return k.outputs[0]

    def math_node(op, a, b):
        k = n.new('ShaderNodeMath')
        k.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                k.inputs[i].default_value = v
            else:
                link(v, k.inputs[i])
        return k.outputs[0]
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.34, 0.66
    ramp.color_ramp.elements[0].color = (*low, 1)
    ramp.color_ramp.elements[1].color = (*high, 1)
    blend = math_node('ADD', math_node('MULTIPLY', noise(scale, 4.0), 1.0 - grain), math_node('MULTIPLY', noise(fine, 2.0), grain))
    link(blend, ramp.inputs[0])
    tone = 1.0
    if weave > 0:
        w = n.new('ShaderNodeTexChecker')
        w.inputs['Scale'].default_value = 75.0
        link(coord.outputs['Object'], w.inputs['Vector'])
        tone = math_node('SUBTRACT', 1.0, math_node('MULTIPLY', w.outputs['Fac'], weave))
    shade = n.new('ShaderNodeAmbientOcclusion')
    shade.inputs['Distance'].default_value = 0.22
    shade.samples = 16
    shade.only_local = ALONE
    soft_ao = math_node('ADD', math_node('MULTIPLY', math_node('POWER', shade.outputs['AO'], ao), 0.68), 0.32)
    tone = math_node('MULTIPLY', soft_ao, tone)
    if belly is not None:
        split = n.new('ShaderNodeSeparateXYZ')
        link(coord.outputs['Object'], split.inputs[0])
        rise = n.new('ShaderNodeMapRange')
        rise.interpolation_type = 'SMOOTHSTEP'
        for key, value in zip(('From Min', 'From Max', 'To Min', 'To Max'), (belly[0], belly[1], belly[2], 1.0)):
            rise.inputs[key].default_value = value
        link(math_node('ADD', split.outputs['Z'], math_node('MULTIPLY', math_node('SUBTRACT', noise(scale, 2.0), 0.5), (belly[1] - belly[0]) * 0.6)), rise.inputs['Value'])
        tone = math_node('MULTIPLY', tone, rise.outputs[0])
    mix = n.new('ShaderNodeVectorMath')
    mix.operation = 'SCALE'
    link(ramp.outputs[0], mix.inputs[0])
    link(tone, mix.inputs['Scale'])
    link(mix.outputs[0], emit.inputs[0])
    return m


def unwrap(obs):
    only(*obs)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.006)
    bpy.ops.object.mode_set(mode='OBJECT')


def bake(obs, size, path, samples=24):
    """Peint toutes les matières dans une seule petite image ; un pixel reste un pixel."""
    image = bpy.data.images.new('peau', size, size)
    for m in {slot.material for ob in obs for slot in ob.material_slots}:
        node = m.node_tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        m.node_tree.nodes.active = node
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples = samples
    s.view_settings.view_transform = 'Standard'
    only(*obs)
    bpy.ops.object.bake(type='EMIT', margin=3)
    image.filepath_raw = path
    image.file_format = 'PNG'
    image.save()


def export(obs, path):
    only(*obs)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_materials='EXPORT',
                              export_apply=True, export_animations=False)
