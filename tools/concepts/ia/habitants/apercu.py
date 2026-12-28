"""Aperçu rapide d'une sculpture, sans passer par le jeu : argile grise ou couleurs unies, même
cadrage et même soleil que les photos (portrait_habitant.gd). Sert à corriger les formes en
quelques secondes ; le rendu qui compte reste celui du jeu."""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

FOV = math.radians(26.0)
VIEWS = {'face': -0.45, 'dos': math.pi - 0.5, 'cote': math.pi / 2 - 0.15, 'pres': -0.35, 'devant': 0.0}
SUN = Vector((0.426, -0.609 * -1, -0.669))  # direction des rayons, repère de Blender


def _setup(samples):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 2
    scene.view_settings.view_transform = 'Standard'
    if scene.world is None:
        scene.world = bpy.data.worlds.new('monde')
    scene.world.use_nodes = True
    back = scene.world.node_tree.nodes.get('Background')
    back.inputs[0].default_value = (0.42, 0.50, 0.62, 1)
    back.inputs[1].default_value = 0.75
    return scene


def _clay(name, color):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*[(c / 255) ** 2.2 for c in color], 1)
    b.inputs['Roughness'].default_value = 0.75
    return m


def shoot(obs, png, views=('face',), center=(0, 0.92, 0), radius=1.0, size=(450, 500), samples=10, colors=None, clay=(196, 178, 160)):
    """Photographie des objets. center, radius : cadrage en mètres (repère du jeu) ; colors :
    {matière: (r, v, b)} ; plusieurs vues sont collées côte à côte."""
    from PIL import Image
    scene = _setup(samples)
    old = {}
    for ob in obs:
        old[ob.name] = [s.material for s in ob.material_slots]
        for s in ob.material_slots:
            name = s.material.name if s.material else 'x'
            color = (colors or {}).get(name, clay)
            s.material = _clay('argile_%d_%d_%d' % tuple(int(c) for c in color), color)
    hidden = [o for o in scene.objects if o not in obs and o.type == 'MESH' and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    cam_data = bpy.data.cameras.new('cam')
    cam_data.sensor_fit = 'VERTICAL'
    cam_data.angle = FOV
    cam_data.clip_start = 0.01
    cam = bpy.data.objects.new('cam', cam_data)
    lamp_data = bpy.data.lights.new('soleil', 'SUN')
    lamp_data.energy = 2.9
    lamp_data.angle = 0.03
    lamp = bpy.data.objects.new('soleil', lamp_data)
    for o in (cam, lamp):
        scene.collection.objects.link(o)
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    shots = []
    for view in views:
        h = VIEWS[view] if isinstance(view, str) else float(view)
        # tourner la caméra autour du modèle plutôt que le modèle
        turn = Matrix.Rotation(-h, 4, 'Z')
        c = Vector((center[0], -center[2], center[1]))
        dist = radius / math.tan(FOV / 2)
        eye = c + turn @ Vector((0, dist, dist * 0.13))
        cam.matrix_world = Matrix.Translation(eye) @ (c - eye).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        ray = turn @ Vector((SUN.x, -SUN.y, SUN.z))
        lamp.matrix_world = ray.to_track_quat('-Z', 'Y').to_matrix().to_4x4()
        path = png.replace('.png', '_%s.png' % (view if isinstance(view, str) else 'v%d' % len(shots)))
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        shots.append(Image.open(path).convert('RGB'))
    if len(shots) > 1:
        sheet = Image.new('RGB', (size[0] * len(shots), size[1]))
        for k, im in enumerate(shots):
            sheet.paste(im, (k * size[0], 0))
        sheet.save(png)
    else:
        shots[0].save(png)
    for o in (cam, lamp):
        bpy.data.objects.remove(o)
    for o in hidden:
        o.hide_render = False
    for ob in obs:
        for s, m in zip(ob.material_slots, old[ob.name]):
            s.material = m
