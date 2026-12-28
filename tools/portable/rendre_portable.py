"""Fait d'un habitant relevé dans le jeu (relever.gd) un modèle ordinaire, pour Godot, Unreal ou Blender :
un seul corps souple sur un squelette aux noms d'Unreal, ses animations, et des matières PBR.

  python rendre_portable.py <dossier relevé> <modèle> <dossier de sortie> [glb] [fbx]

Sortie : <Modèle>.glb (glTF 2.0, mètres), <Modèle>.fbx (centimètres, pour Unreal), les images à part et un
LISEZ-MOI. Blender 5 : pip install bpy pillow numpy. Tout passe par exporter.sh."""
import base64
import json
import math
import os
import sys

import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

# --- Réglages ---------------------------------------------------------------------------------------

# Repère du jeu (-Z devant, +Y en haut, +X à sa droite) vers Blender (-Y devant, +Z en haut).
# Une fois exporté, il regarde vers +Z en glTF, comme le veut la norme.
C = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float)

WRIST = 0.082      # m : de la poignée à la jointure du poignet (soft_joints.gd, wrist_at)
# Os : parent, départ et bout (repère du jeu, m : un point, une articulation relevée, ou l'articulation et un
# écart), ce qui l'anime (articulation du jeu ; None : immobile sur son parent). Côté droit : +X.
BONES = {
    'root': (None, (0, 0, 0), (0, 0, 0.15), None),
    'pelvis': ('root', (0, 0.93, 0), (0, 1.00, 0), 'hips'),
    'spine_01': ('pelvis', (0, 0.945, 0), (0, 1.000, 0), 'spine'),
    'spine_02': ('spine_01', (0, 1.000, 0), (0, 1.055, 0), 'spine'),
    'spine_03': ('spine_02', (0, 1.055, 0), (0, 1.400, 0), 'spine'),
    'neck_01': ('spine_03', (0, 1.470, 0.01), (0, 1.550, 0.005), 'neck'),
    'head': ('neck_01', (0, 1.550, 0.005), (0, 1.780, 0), 'neck'),
}
for s, x in (('l', -1), ('r', 1)):
    BONES.update({
        'clavicle_' + s: ('spine_03', (0.045 * x, 1.405, 0), 'arm_' + s, None),
        'upperarm_' + s: ('clavicle_' + s, 'arm_' + s, 'elbow_' + s, 'arm_' + s),
        'lowerarm_' + s: ('upperarm_' + s, 'elbow_' + s, 'joint_' + s, 'elbow_' + s),
        'hand_' + s: ('lowerarm_' + s, 'joint_' + s, 'wrist_' + s, 'wrist_' + s),
        'thigh_' + s: ('pelvis', 'leg_' + s, 'knee_' + s, 'leg_' + s),
        'calf_' + s: ('thigh_' + s, 'knee_' + s, 'ankle_' + s, 'knee_' + s),
        'foot_' + s: ('calf_' + s, 'ankle_' + s, ('ankle_' + s, (0, -0.050, -0.115)), 'ankle_' + s),
        'ball_' + s: ('foot_' + s, ('ankle_' + s, (0, -0.050, -0.115)), ('ankle_' + s, (0, -0.050, -0.200)), None),
    })
BONES['weapon_r'] = ('hand_r', 'weapon', ('weapon', (0, 0, -0.30)), 'weapon')
BONES['shield_l'] = ('lowerarm_l', 'shield', ('shield', (0, 0, -0.20)), 'shield')
# L'étoffe sous la ceinture pend à des os à elle, devant et derrière : à gauche, au milieu et à droite, pliés à
# hauteur du genou. Le jeu la fait tomber dans son shader (soft_joints.gd, hang ; body.gdshader, sway).
BELT = 0.90                # d'où elle pend (SKIRT.top)
CLOTH = {'out': 0.12, 'wide': 0.13, 'fold': 0.45, 'end': 0.80, 'soft': 0.07}   # m : du milieu au tissu, au côté ; sous la ceinture
for face, z in (('front', -1), ('back', 1)):
    for column, x in (('l', -1), ('m', 0), ('r', 1)):
        top, low, end = ((CLOTH['wide'] * x, BELT - down, CLOTH['out'] * z) for down in (0, CLOTH['fold'], CLOTH['end']))
        name = f'skirt_{face}_{column}_'
        BONES[name + '01'] = ('pelvis', top, low, name + '01')
        BONES[name + '02'] = (name + '01', low, end, name + '02')
HALF, LEAD, ROUND = 0.12, 0.11, 0.05        # les mêmes dans body.gdshader : d'une jambe à l'autre, la jambe qui pousse, l'arrondi
# Part de la rotation du buste (ou de la tête) que prend chaque os de la chaîne.
SHARE = {'spine_01': 0.34, 'spine_02': 0.67, 'spine_03': 1.0, 'neck_01': 0.4, 'head': 1.0}
ARMS = ('upperarm', 'lowerarm', 'hand', 'weapon', 'shield')    # suivent le buste, quel que soit le partage du dos

# Ce que le jeu plie dans son shader, rendu par des poids ordinaires (m). Le reste des parts vient du modèle.
WAIST = (0.82, 1.07)       # du bassin à la poitrine (soft_joints.gd, WAIST)
CLAVICLE = ((0.10, 0.23), (1.15, 1.30))     # l'épaule se rattache à la clavicule : écart du milieu, hauteur
TOES = (-0.085, -0.140)    # le bout du pied, devant la cheville
LEAST = 0.002              # part trop petite pour compter
MOST = 4                   # os par sommet : ce que lisent tous les moteurs

# Zones du jeu (body_paint.gdshaderinc) en PBR : métal, rugosité, éclat de la couleur, lumière propre.
PAINTED, METAL, GLOWING = 0, 7, 8
STIFF = 0.5                # le vert d'un long fourreau (soft_joints.gd, STIFF_MARK)
SURFACES = {PAINTED: (0.0, 0.95, 1.0, False), METAL: (0.2, 0.45, 1.25, False), GLOWING: (0.0, 0.95, 1.0, True)}
GLOW = 1.3
EDGE = 5                   # points de marge autour de chaque morceau de l'image

A_POSE = 45.0              # degrés : bras écartés dans « Pose_A », pour transférer d'autres gestes


# --- Lecture ----------------------------------------------------------------------------------------

def table(text, wide, kind='<f4'):
    out = np.frombuffer(base64.b64decode(text), kind)
    return out.reshape(-1, wide).astype(float if kind == '<f4' else int)


def mat(row):
    m = np.eye(4)
    m[:3, :3] = np.array(row[:9]).reshape(3, 3).T
    m[:3, 3] = row[9:]
    return m


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# --- Poids ------------------------------------------------------------------------------------------

def shoulder(at, part):
    """Ce qui tient au buste : le haut du dos, ou la clavicule près de l'épaule."""
    k = part * smooth(*CLAVICLE[0], np.abs(at[:, 0])) * smooth(*CLAVICLE[1], at[:, 1])
    left = at[:, 0] < 0
    return {'spine_03': part - k, 'clavicle_l': k * left, 'clavicle_r': k * ~left}


def trunk(at, before, after, skirt, stiff):
    """Buste et bassin : la taille plie, l'étoffe pend à ses os, ce qui est posé sur un bras le suit."""
    low = skirt | (at[:, 1] < WAIST[1])
    hangs = low & (before > 0)
    fall = np.where(hangs, before, 0)
    up = 1 - np.where(hangs, 1 - smooth(*WAIST, BELT - fall), np.where(low, after, 0))
    right, left = np.where(low, 0, before), np.where(low, 0, after)
    hips = np.clip(1 - 2 * up, 0, 1)                    # du bassin au milieu du dos, puis au haut
    chest = np.clip(2 * up - 1, 0, 1)
    out = {'spine_02': 1 - hips - chest, 'upperarm_r': right, 'upperarm_l': left, **shoulder(at, np.clip(chest - right - left, 0, 1))}
    cloth = hips * fall / (fall + ROUND)
    out['pelvis'] = hips - cloth
    bent = smooth(CLOTH['fold'] - CLOTH['soft'], CLOTH['fold'] + CLOTH['soft'], fall) * ~stiff
    beside = np.clip(at[:, 0] / CLOTH['wide'], -1, 1)
    for face, a in (('front', 1 - after), ('back', after)):
        for column, b in (('l', np.clip(-beside, 0, 1)), ('m', 1 - np.abs(beside)), ('r', np.clip(beside, 0, 1))):
            out[f'skirt_{face}_{column}_01'] = cloth * a * b * (1 - bent)
            out[f'skirt_{face}_{column}_02'] = cloth * a * b * bent
    return out


def weigh(joint, at, before, after, hard, stiff):
    """Les os qui tiennent chaque sommet : {os: parts}. at : sa place au repos, vue de la personne ; before, after :
    de combien l'os d'avant et l'os d'après le tiennent dans le jeu (soft_joints.gd) ; hard : du métal ; stiff : un
    long objet qui pend sans plier."""
    limb, side = (joint[:-2], joint[-1]) if joint[-2:] in ('_l', '_r') else (joint, '')
    own = 1 - before - after
    if limb in ('hips', 'chest'):
        return trunk(at, before, after, np.full(len(at), limb == 'hips'), stiff)
    if limb == 'neck':                                  # le bas de la gorge reste au buste ; le cou, entre les deux
        k = SHARE['neck_01']
        turn = 1 - before
        return {'spine_03': np.clip(1 - turn / k, 0, 1), 'neck_01': np.where(turn < k, turn / k, (1 - turn) / (1 - k)),
                'head': np.clip((turn - k) / (1 - k), 0, 1)}
    if limb == 'arm':
        return {'upperarm_' + side: own, 'lowerarm_' + side: after, **shoulder(at, before)}
    if limb == 'elbow':
        return {'upperarm_' + side: before, 'lowerarm_' + side: own, 'hand_' + side: after}
    if limb == 'wrist':
        return {'hand_' + side: own, 'lowerarm_' + side: after}
    if limb == 'leg':
        return {'thigh_' + side: own, 'calf_' + side: after}
    if limb == 'knee':
        return {'thigh_' + side: before, 'calf_' + side: own}
    if limb == 'ankle':
        toes = np.where(hard, 0, smooth(*TOES, at[:, 2]))
        return {'foot_' + side: 1 - toes, 'ball_' + side: toes}
    return {{'weapon': 'weapon_r', 'shield': 'shield_l'}[limb]: np.ones(len(at))}


# --- Mailles ----------------------------------------------------------------------------------------

class Heap:
    """Des pièces réunies en une seule maille."""

    def __init__(self):
        self.at, self.normal, self.uv, self.tris, self.zones, self.weights, self.count = [], [], [], [], [], {}, 0

    def add(self, piece, rest, model):
        m = rest[piece['joint']] @ mat(piece['place'])
        at = table(piece['at'], 3) @ m[:3, :3].T + m[:3, 3]
        tris = table(piece['index'], 3, '<i4')
        # Le jeu tourne ses faces dans l'autre sens que Blender ; une pièce en miroir les a déjà retournées.
        tris = tris if np.linalg.det(m[:3, :3]) < 0 else tris[:, ::-1]
        color = table(piece['color'], 4)
        zone = np.round(color[:, 0] * 8).astype(int)
        odd = set(np.unique(zone)) - set(SURFACES)
        if odd:
            sys.exit(f'{model} : zones {sorted(odd)} teintées par le jeu, pas encore rendues ici')
        self.at.append(at)
        self.normal.append(table(piece['normal'], 3) @ np.linalg.inv(m[:3, :3]))
        self.uv.append(table(piece['uv'], 2))
        self.tris.append(tris + self.count)
        self.zones.append(zone[tris[:, 0]])
        weights = weigh(piece['joint'], at, color[:, 2], np.round(1 - color[:, 3], 4), zone == METAL, np.abs(color[:, 1] - STIFF) < 0.1)
        for bone, w in weights.items():
            self.weights.setdefault(bone, []).append((self.count, w))
        self.count += len(at)

    def shares(self):
        """Les parts de chaque os, les MOST plus grandes, dont la somme fait un."""
        names = list(self.weights)
        out = np.zeros((self.count, len(names)))
        for k, bone in enumerate(names):
            for start, w in self.weights[bone]:
                out[start:start + len(w), k] = w
        out[out < LEAST] = 0
        if len(names) > MOST:
            least = np.sort(out, 1)[:, -MOST][:, None]
            out[out < least] = 0
        total = out.sum(1, keepdims=True)
        assert total.min() > 0.5, 'un sommet ne tient à aucun os'
        return names, out / total

    def build(self, name, paint, rig, scale):
        at, n = np.concatenate(self.at) @ C.T * scale, np.concatenate(self.normal) @ C.T
        uv, tris = np.concatenate(self.uv), np.concatenate(self.tris)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(at.tolist(), [], tris.tolist())
        assert len(mesh.polygons) == len(tris)
        flat = uv[tris.ravel()].copy()
        flat[:, 1] = 1 - flat[:, 1]
        mesh.uv_layers.new(name='UVMap').data.foreach_set('uv', flat.ravel())
        mesh.materials.append(paint)
        mesh.polygons.foreach_set('use_smooth', np.ones(len(tris), bool))
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        mesh.normals_split_custom_set_from_vertices(n.tolist())
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        names, shares = self.shares()
        for k, bone in enumerate(names):
            group = obj.vertex_groups.new(name=bone)
            for i in np.nonzero(shares[:, k])[0]:
                group.add([int(i)], float(shares[i, k]), 'REPLACE')
        obj.parent = rig
        obj.modifiers.new('Armature', 'ARMATURE').object = rig


# --- Images et matière ------------------------------------------------------------------------------

def textures(name, picture, heaps, out):
    """Couleur, ORM (occlusion, rugosité, métal) et lumière propre, d'après les zones du jeu."""
    base = Image.open(picture).convert('RGB')
    size = tuple(2 ** math.ceil(math.log2(side)) for side in base.size)     # sans quoi Unreal ne la réduit pas de loin
    base = base.resize(size, Image.LANCZOS) if size != base.size else base
    zones = list(SURFACES)
    mask = Image.new('L', size, zones.index(PAINTED))
    draw = ImageDraw.Draw(mask)
    for wide in (EDGE, 0):                      # d'abord une marge autour de chaque morceau, puis les morceaux
        for heap in heaps:
            uv = np.concatenate(heap.uv) * size
            for corners, zone in zip(uv[np.concatenate(heap.tris)], np.concatenate(heap.zones)):
                points = [tuple(p) for p in corners]
                draw.polygon(points, fill=zones.index(zone))
                if wide:
                    draw.line(points + points[:1], fill=zones.index(zone), width=wide)
    zone, color = np.asarray(mask), np.asarray(base)
    how = np.array([SURFACES[z][:3] for z in zones])
    orm = np.stack([np.full(len(zones), 255), how[:, 1] * 255, how[:, 0] * 255], 1).round().astype(np.uint8)[zone]
    gain = np.round(np.arange(256)[None] * how[:, 2:3] ** (1 / 2.2)).clip(0, 255).astype(np.uint8)
    lit = np.isin(zone, [i for i, z in enumerate(zones) if SURFACES[z][3]])
    images = {'BaseColor': gain[zone[..., None], color], 'ORM': orm}
    if lit.any():
        images['Emissive'] = np.where(lit[..., None], color, 0).astype(np.uint8)
    paths = {}
    for kind, data in images.items():
        paths[kind] = os.path.join(out, 'textures', f'T_{name}_{kind}.png')
        Image.fromarray(data).save(paths[kind])
    return paths


def material(name, paths):
    m = bpy.data.materials.new('M_' + name)
    m.use_nodes = True
    m.use_backface_culling = False
    tree = m.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')

    def image(kind, data=False):
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = bpy.data.images.load(paths[kind])
        if data:
            node.image.colorspace_settings.name = 'Non-Color'
        return node.outputs['Color']
    tree.links.new(image('BaseColor'), shader.inputs['Base Color'])
    split = tree.nodes.new('ShaderNodeSeparateColor')
    tree.links.new(image('ORM', True), split.inputs[0])
    tree.links.new(split.outputs['Green'], shader.inputs['Roughness'])
    tree.links.new(split.outputs['Blue'], shader.inputs['Metallic'])
    if 'Emissive' in paths:
        tree.links.new(image('Emissive'), shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value = GLOW
    return m


# --- Squelette et animations ------------------------------------------------------------------------

def point(where, rest):
    if isinstance(where, str) and where.startswith('joint_'):       # la jointure du poignet, un peu avant la poignée
        elbow, hold = (rest[j + where[-2:]][:3, 3] for j in ('elbow', 'wrist'))
        return hold + (elbow - hold) / np.linalg.norm(elbow - hold) * WRIST
    if isinstance(where, str):
        return rest[where][:3, 3]
    if isinstance(where[0], str):
        return (rest[where[0]] @ [*where[1], 1])[:3]
    return np.array(where, float)


def skeleton(rest, scale):
    data = bpy.data.armatures.new('Armature')
    rig = bpy.data.objects.new('Armature', data)   # Unreal écarte l'objet qui porte ce nom, « root » devient la racine
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name, (parent, a, b, _) in BONES.items():
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = C @ point(a, rest) * scale, C @ point(b, rest) * scale
        upright = abs((bone.tail - bone.head).normalized().z) > 0.6
        bone.align_roll(Vector((0, -1, 0)) if upright else Vector((0, 0, 1)))
        if parent:
            bone.parent = data.edit_bones[parent]
        bone.use_deform = True
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig


def draped(cloth):
    """Où l'étoffe emmène chacun de ses os, vue du bassin (sway, dans body.gdshader)."""
    fronts, backs, sides = np.reshape(cloth[:6], (2, 3)), np.reshape(cloth[6:12], (2, 3)), np.reshape(cloth[12:], (2, 2))
    out = {}
    for face, ways, z in (('front', fronts, -1), ('back', backs, 1)):
        edge = LEAD * np.clip(4 * (ways[0, 0] - ways[1, 0]), -1, 1)      # la jambe qui pousse le plus emporte le milieu
        for column, x in (('l', -CLOTH['wide']), ('m', 0), ('r', CLOTH['wide'])):
            k = smooth(edge - HALF, edge + HALF, x)
            angles = ways[0, :2] * (1 - k) + ways[1, :2] * k
            k = smooth(-HALF, HALF, x)
            aside = sides[0] * (1 - k) + sides[1] * k
            at = np.array([x, BELT, CLOTH['out'] * z])
            move = np.zeros(3)
            for level, angle, slope in zip(('01', '02'), angles, aside):
                rise = math.sqrt(1 - slope * slope)
                way = np.array([slope, -rise * math.cos(angle), rise * math.sin(angle) * z])
                m = np.eye(4)
                m[:3, :3] = Vector((0, -1, 0)).rotation_difference(Vector(way)).to_matrix()
                m[:3, 3] = at + move - m[:3, :3] @ at
                out[f'skirt_{face}_{column}_{level}'] = m
                move += CLOTH['fold'] * (way - (0, -1, 0))
                at = at - (0, CLOTH['fold'], 0)
    return out


def between(a, b, k):
    """Entre deux poses d'un os : on tourne au plus court."""
    a, b = Matrix(a), Matrix(b)
    out = np.array(a.to_quaternion().slerp(b.to_quaternion(), k).to_matrix().to_4x4())
    out[:3, 3] = a.translation.lerp(b.translation, k)
    return out


def local_poses(frame, rest, bind, scale):
    """La pose d'une image du jeu, en rotations et déplacements propres à chaque os."""
    turn = np.eye(4)
    turn[:3, :3] = C
    size = np.diag([scale, scale, scale, 1.0])
    inv = np.linalg.inv
    moved = {k: mat(v) @ inv(rest[k]) for k, v in frame.items() if k != 'cloth'}
    moved.update({k: moved['hips'] @ m for k, m in draped(frame['cloth']).items()})
    delta = {k: size @ turn @ m @ turn.T @ inv(size) for k, m in moved.items()}
    pose, out = {}, {}
    for name, (parent, _, _, drive) in BONES.items():
        rel = inv(bind[parent]) @ bind[name] if parent else bind[name]
        stay = pose[parent] @ rel if parent else rel
        if drive is None:
            pose[name] = stay
        elif drive in ('spine', 'neck'):          # rotation partagée le long de la chaîne, os toujours joints
            a, b = (delta['hips'], delta['chest']) if drive == 'spine' else (delta['chest'], delta['neck'])
            pose[name] = stay.copy()
            pose[name][:3, :3] = between(a, b, SHARE[name])[:3, :3] @ bind[name][:3, :3]
        elif drive == 'hips':
            pose[name] = delta['hips'] @ bind[name]
        else:                                      # membres : la même place que dans le jeu, vue du buste ou du bassin
            onto = pose['spine_03'] @ inv(bind['spine_03']) @ inv(delta['chest']) if name[:-2] in ARMS else np.eye(4)
            pose[name] = onto @ delta[drive] @ bind[name]
        out[name] = inv(rel) @ (inv(pose[parent]) if parent else np.eye(4)) @ pose[name]
    return out


def closed(poses, melt):
    """Un geste qui boucle : ses dernières images, relevées après la fin, se fondent dans les premières."""
    last = len(poses) - 1 - melt
    start = [{b: between(poses[last + k][b], poses[k][b], float(smooth(0, melt, k))) for b in BONES} for k in range(melt)]
    return start + poses[melt:last] + [poses[last]]


def a_pose(bind):
    """Bras écartés de A_POSE degrés, à partir de la pose sculptée (bras le long du corps)."""
    out = {name: np.eye(4) for name in BONES}
    for s, way in (('l', -1), ('r', 1)):
        turn = np.array(Matrix.Rotation(math.radians(A_POSE) * way, 3, 'Y'))
        b = bind['upperarm_' + s][:3, :3]
        out['upperarm_' + s][:3, :3] = b.T @ turn @ b
    return out


def record(rig, name, poses, loop):
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    action.use_cyclic = loop
    slot = action.slots.new('OBJECT', rig.name)
    bag = anim_utils.action_ensure_channelbag_for_slot(action, slot)
    times = np.arange(len(poses), dtype=float)
    for bone in BONES:
        local = [Matrix(p[bone]) for p in poses]
        turns = [m.to_quaternion() for m in local]
        for a, b in zip(turns, turns[1:]):
            if a.dot(b) < 0:
                b.negate()
        moves = np.array([m.to_translation() for m in local])
        still = np.abs(moves).max() < 2e-5 * max(1.0, rig['cm'])
        tracks = [('rotation_quaternion', np.array([tuple(q) for q in turns]))] + ([] if still else [('location', moves)])
        for path, values in tracks:
            for axis in range(values.shape[1]):
                curve = bag.fcurves.new(f'pose.bones["{bone}"].{path}', index=axis)
                curve.keyframe_points.add(len(times))
                curve.keyframe_points.foreach_set('co', np.stack([times, values[:, axis]], 1).ravel())
                curve.keyframe_points.foreach_set('interpolation', np.ones(len(times), int))   # linéaire
                curve.update()
    return action, slot


# --- Montage ----------------------------------------------------------------------------------------

def build(taken, name, heaps, paths, scale):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = taken['rate']
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0 / scale
    scale *= taken['scale']
    rest = {k: mat(v) for k, v in taken['rest'].items() if k != 'cloth'}
    rig = skeleton(rest, scale)
    rig['cm'] = scale
    bind = {b.name: np.array(b.matrix_local) for b in rig.data.bones}
    paint = material(name, paths)
    for part, heap in heaps.items():
        heap.build(f'{name}_{part}', paint, rig, scale)
    for bone in rig.pose.bones:
        bone.rotation_mode = 'QUATERNION'
    rig.animation_data_create()
    longest = 0
    for clip, how in taken['clips'].items():
        poses = [local_poses(f, rest, bind, scale) for f in how['frames']]
        if 'melt' in how:
            poses = closed(poses, how['melt'])
            how['gap'] = max(np.abs(poses[0][b] - poses[-1][b])[:3, :3].max() for b in BONES)
        action, slot = record(rig, clip, poses, 'melt' in how)
        how['seconds'] = (len(poses) - 1) / taken['rate']
        longest = max(longest, len(poses))
        if clip == 'Repos':
            rig.animation_data.action, rig.animation_data.action_slot = action, slot
    record(rig, 'Pose_A', [a_pose(bind)] * 2, False)
    scene.frame_start, scene.frame_end = 0, longest - 1
    scene.frame_set(0)


NOTES = """# {name}

Sorti du jeu par `tools/portable/exporter.sh {model}`, tel qu'on l'y voit ({day}).

| Fichier | Pour |
|---|---|
| `{name}.glb` | Godot, Blender, web, et Unreal (importation glTF). Tout est dedans. |
| `{name}.fbx` | Unreal (centimètres). |
| `textures/` | Les images à part : couleur, ORM (occlusion, rugosité, métal){glow}. |

{parts}
Squelette : {bones} os au plus {most} par sommet. Le corps a les noms du mannequin d'Unreal ; s'y ajoutent `weapon_r`,
`shield_l` et les os de l'étoffe sous la ceinture (`skirt_…`).

| Animation | Durée | |
|---|---|---|
{clips}
Animations sur place, {rate} images par seconde. `Pose_A` (bras écartés) sert à transférer d'autres gestes.

- Godot : cocher la boucle sur les animations qui bouclent. Il regarde vers +Z ; ceux du jeu, vers -Z.
- Unreal : importer comme Skeletal Mesh, avec un squelette neuf, puis brancher `ORM` dans la matière (vert :
  rugosité, bleu : métal, sRGB décoché), que le FBX ne transporte pas. Ses gestes à lui passent par l'IK Retargeter.
- Le jeu fait tomber l'arme et cache le bouclier à la mort : ce sont des mailles à part, à cacher pareil.
- Avec d'autres gestes que les siens, les os `skirt_…` ne bougent pas seuls : leur donner une simulation (dans Unreal,
  un nœud RigidBody ou l'étoffe Chaos ; dans Godot, SpringBoneSimulator3D).
"""


def notes(taken, name, heaps, paths, out):
    lines = []
    for clip, how in taken['clips'].items():
        facts = ['boucle'] if 'melt' in how else []
        if how.get('speed', 0) > 0:
            facts.append('%.2f m/s' % how['speed'])
        if how.get('impact'):
            facts.append('part ou touche à %.2f s' % how['impact'])
        lines.append('| %s | %.2f s | %s |' % (clip, how['seconds'], ', '.join(facts)))
    parts = ''.join(f'- `{name}_{part}` : {sum(map(len, h.tris))} triangles\n' for part, h in heaps.items())
    day = bpy.app.version_string
    with open(os.path.join(out, 'LISEZ-MOI.md'), 'w', encoding='utf-8') as file:
        file.write(NOTES.format(name=name, model=taken['model'], parts=parts, bones=len(BONES), most=MOST, clips='\n'.join(lines) + '\n',
                                rate=taken['rate'], day='Blender ' + day, glow=', lumière' if 'Emissive' in paths else ''))


def main():
    source, model, out = sys.argv[1:4]
    kinds = sys.argv[4:] or ['glb', 'fbx']
    name = model.title()
    with open(os.path.join(source, model + '.json'), encoding='utf-8') as file:
        taken = json.load(file)
    rest = {k: mat(v) for k, v in taken['rest'].items() if k != 'cloth'}
    heaps = {}
    for piece in taken['pieces']:
        heaps.setdefault(piece['part'], Heap()).add(piece, rest, model)
    os.makedirs(os.path.join(out, 'textures'), exist_ok=True)
    paths = textures(name, os.path.join(source, model + '.png'), list(heaps.values()), out)
    if 'glb' in kinds:
        build(taken, name, heaps, paths, 1.0)
        bpy.ops.export_scene.gltf(filepath=f'{out}/{name}.glb', export_format='GLB', export_yup=True, export_animation_mode='ACTIONS',
                                  export_skins=True, export_def_bones=False, export_force_sampling=True, export_optimize_animation_size=True,
                                  export_anim_slide_to_zero=True, export_tangents=False, export_apply=False,
                                  export_rest_position_armature=True)
    if 'fbx' in kinds:
        build(taken, name, heaps, paths, 100.0)
        bpy.ops.export_scene.fbx(filepath=f'{out}/{name}.fbx', object_types={'ARMATURE', 'MESH'}, global_scale=1.0, apply_unit_scale=True,
                                 apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y', add_leaf_bones=False,
                                 use_armature_deform_only=False, mesh_smooth_type='FACE', bake_anim=True, bake_anim_use_all_actions=True,
                                 bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                                 path_mode='COPY', embed_textures=True)
    notes(taken, name, heaps, paths, out)
    worst = max((how['gap'], clip) for clip, how in taken['clips'].items() if 'gap' in how)
    print('%s : %d triangles, %d gestes, pire raccord de boucle %.4f (%s)' % (
        name, sum(len(t) for h in heaps.values() for t in h.tris), len(taken['clips']), *worst))


main()
