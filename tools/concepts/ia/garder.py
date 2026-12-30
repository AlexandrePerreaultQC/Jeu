"""Garde un modèle proposé, choisi ou non, en un seul .glb ordinaire : ses images et ses matières PBR sont dedans.
Il s'ouvre dans Godot, Unreal et Blender, et d'un double-clic dans la visionneuse 3D de Windows.

  python garder.py <dossier des modèles> <dossier de sortie> [NN ou NN-k, …]

Règle d'Alexandre (29 déc. 2026) : tous les modèles générés sont gardés, même ceux qu'il ne choisit pas. Il n'y a
besoin que de Python, numpy et pillow. Deux sortes de modèles :
- une image à lui (armes, armures, joueur, butin) : NN-k.glb et NN-k.png, les zones dites par le nom des matières ;
- des images de matières partagées (décor, nature, bâtiments, meubles, lieux isolés) : NN-k.glb et NN-k.json (« images », « paints »)."""
import glob
import importlib
import io
import json
import os
import re
import struct
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHOPS = ('meubles', 'batiments', 'isoles', 'nature', 'village', 'armes')   # où sont les scripts eNN_….py
QUALITY = 92                         # des images JPEG ; ce qui a une découpe reste en PNG
SRGB = 2.2                           # comme body_paint.gdshaderinc
# Zones de body_paint.gdshaderinc, par le début du nom de la matière (graver.gd), et leur teinte par défaut
# (body_parts.gd, BASE) : l'image y est grise, le jeu la teint.
ZONES = {'tunique': 1, 'galon': 2, 'braies': 3, 'chaperon': 4, 'peau': 5, 'cheveux': 6, 'metal': 7, 'lueur': 8}
TINTS = {1: (0.55, 0.16, 0.13), 2: (0.68, 0.54, 0.29), 3: (0.31, 0.29, 0.25), 4: (0.15, 0.37, 0.40), 5: (0.77, 0.56, 0.43), 6: (0.33, 0.21, 0.12)}
METAL, GLOWING = 7, 8
PALE, KEEP = 1.85, 0.84              # éclat et part de couleur gardés par la teinture (body_paint.gdshaderinc)
# Les pièces d'un membre sont faites autour de son articulation : les voici à leur place, bras le long du corps (m,
# body_parts.gd ; la personne regarde vers -z, sa droite est +x). Sans « _d » ni « _g », la gauche est son miroir.
ARM, ELBOW, HAND, LEG, KNEE = (0.305, 1.375, 0.0), (0.305, 1.110, 0.0), (0.305, 0.845, -0.03), (0.115, 0.820, 0.0), (0.115, 0.410, 0.0)
JOINTS = {'bras': ARM, 'avant_bras': ELBOW, 'poing': HAND, 'cuisse': LEG, 'tibia': KNEE, 'pied': KNEE,
          'epaule': ARM, 'canon': ARM, 'jambiere': KNEE, 'botte': KNEE}
LINEAR_WRAP = {'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}


def read(path):
    """Un .glb : sa description et ses octets."""
    with open(path, 'rb') as f:
        magic, _, _ = struct.unpack('<4sII', f.read(12))
        assert magic == b'glTF', path
        size, _ = struct.unpack('<I4s', f.read(8))
        about = json.loads(f.read(size))
        size, _ = struct.unpack('<I4s', f.read(8))
        return about, bytearray(f.read(size))


def write(path, about, data):
    data += b'\0' * (-len(data) % 4)
    about['buffers'] = [{'byteLength': len(data)}]
    text = json.dumps(about, ensure_ascii=False, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    with open(path + '.tmp', 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(text) + 8 + len(data)))
        f.write(struct.pack('<I4s', len(text), b'JSON') + text)
        f.write(struct.pack('<I4s', len(data), b'BIN\0'))
        f.write(data)
    os.replace(path + '.tmp', path)


class Pictures:
    """Les images d'un modèle, ajoutées une seule fois chacune ; « packed » les garde d'un modèle à l'autre."""
    packed = {}

    def __init__(self, about, data):
        self.about, self.data, self.at = about, data, {}
        about.update(images=[], textures=[], samplers=[dict(LINEAR_WRAP)])

    def texture(self, path, cut=False):
        """L'indice de la texture faite de cette image, ou None si elle n'existe pas."""
        if not os.path.exists(path):
            return None
        if path not in self.at:
            if path not in self.packed:
                self.packed[path] = self._pack(path)
            kind, raw = self.packed[path]
            self.data += b'\0' * (-len(self.data) % 4)
            self.about['bufferViews'].append({'buffer': 0, 'byteOffset': len(self.data), 'byteLength': len(raw)})
            self.data += raw
            self.about['images'].append({'name': os.path.splitext(os.path.basename(path))[0], 'mimeType': kind, 'bufferView': len(self.about['bufferViews']) - 1})
            self.about['textures'].append({'sampler': 0, 'source': len(self.about['images']) - 1})
            self.at[path] = len(self.about['textures']) - 1
        return self.at[path]

    @staticmethod
    def _pack(path):
        image, out = Image.open(path), io.BytesIO()
        if image.mode == 'RGBA':
            image.save(out, 'PNG', optimize=True)
            return 'image/png', out.getvalue()
        image.convert('RGB').save(out, 'JPEG', quality=QUALITY, subsampling=0)
        return 'image/jpeg', out.getvalue()


def dye(tint):
    """La teinte d'une zone, telle que le jeu l'applique, en facteur de couleur glTF (linéaire, 1 au plus)."""
    grey = sum(c * k for c, k in zip(tint, (0.3, 0.59, 0.11)))
    return [round(min((PALE * (grey + (c - grey) * KEEP)) ** SRGB, 1.0), 4) for c in tint] + [1.0]


def painted(m, card, picture):
    """Matière d'un modèle qui a son image à lui."""
    zones = [*ZONES.items(), *card.get('zones', {}).items()]     # la dernière qui convient l'emporte
    zone = next((z for start, z in reversed(zones) if m['name'].startswith(start)), 0)
    pbr = {'baseColorTexture': {'index': picture}, 'metallicFactor': 0.2 if zone == METAL else 0.0, 'roughnessFactor': 0.45 if zone == METAL else 0.95}
    if zone in TINTS:
        pbr['baseColorFactor'] = dye(TINTS[zone])
    out = {'name': m['name'], 'doubleSided': True, 'pbrMetallicRoughness': pbr}
    if zone == GLOWING:
        out.update(emissiveTexture={'index': picture}, emissiveFactor=[1.0, 1.0, 1.0])
    return out


def tiled(m, card, pictures):
    """Matière d'un modèle fait d'images partagées : lieux.gd (_paint) dit ce que veut chaque réglage."""
    name, set_up = m['name'], card['paints'].get(m['name'], {})
    color = pictures.texture('%s/%s_a.png' % (card['images'], name))
    pbr = {'metallicFactor': set_up.get('metal', 0.0), 'roughnessFactor': set_up.get('rough', 0.9)}
    if color is not None:
        pbr['baseColorTexture'] = {'index': color}
    out = {'name': name, 'pbrMetallicRoughness': pbr}
    bumps = pictures.texture('%s/%s_n.png' % (card['images'], name))
    if bumps is not None:
        out['normalTexture'] = {'index': bumps, 'scale': set_up.get('bump', 1.0)}
    if set_up.get('two') or 'leaf' in set_up:
        out['doubleSided'] = True
    if 'cut' in set_up:
        out.update(alphaMode='MASK', alphaCutoff=set_up['cut'])
    elif 'glass' in set_up:
        pbr['baseColorFactor'] = [1.0, 1.0, 1.0, set_up['glass']]
        out['alphaMode'] = 'BLEND'
    elif set_up.get('blend'):
        out['alphaMode'] = 'BLEND'
    if 'glow' in set_up:                                         # [de jour, de nuit] : ici la nuit, à baisser le jour
        out['emissiveFactor'] = [1.0, 1.0, 1.0]
        if color is not None:
            out['emissiveTexture'] = {'index': color}
        out['extensions'] = {'KHR_materials_emissive_strength': {'emissiveStrength': set_up['glow'][1]}}
        out['extras'] = {'eclat_de_jour': set_up['glow'][0]}
    return out


def upright(about, paired=False):
    """Met à leur place les pièces d'un corps, et double d'un miroir celles qui ne sont faites que pour la droite. paired : « _d » sans
    « _g » en est une aussi (PNJ 11 à 20) ; sinon ce qui manque à gauche manque exprès, comme une jambe de bois."""
    scene = about['scenes'][about.get('scene', 0)]
    names = [n.get('name', '') for n in about['nodes']]
    for node in list(about['nodes']):
        name = node.get('name', '')
        limb = name[:-2] if name.endswith(('_d', '_g')) else name
        if limb not in JOINTS or 'mesh' not in node:
            continue
        x, y, z = JOINTS[limb]
        node['translation'] = [-x if name.endswith('_g') else x, y, z]
        if limb + '_g' not in names and (limb == name or paired):
            about['nodes'].append({**node, 'name': limb + '_g', 'translation': [-x, y, z], 'scale': [-1.0, 1.0, 1.0]})
            scene['nodes'].append(len(about['nodes']) - 1)


def stand(about, stance):
    """Met debout une bête, dont chaque pièce est faite autour de son os : [pièce, nom, matrice], une patte pouvant servir plusieurs fois."""
    meshes = {n['name']: n['mesh'] for n in about['nodes']}
    about['nodes'] = [{'name': name, 'mesh': meshes[piece], 'matrix': at} for piece, name, at in stance if piece in meshes]
    about['scenes'][about.get('scene', 0)]['nodes'] = list(range(len(about['nodes'])))


def straighten(about, data):
    """Une face sans surface n'a pas de normale : elle en reçoit une, sinon le fichier est refusé par les outils stricts."""
    for at in {p['attributes']['NORMAL'] for m in about['meshes'] for p in m['primitives'] if 'NORMAL' in p['attributes']}:
        a = about['accessors'][at]
        view = about['bufferViews'][a['bufferView']]
        if a['componentType'] != 5126 or view.get('byteStride', 12) != 12:
            continue
        way = np.frombuffer(data, '<f4', a['count'] * 3, view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3).copy()
        long = np.linalg.norm(way, axis=1)
        bad = ~(np.abs(long - 1) < 1e-3)
        if bad.any():
            way[bad] = np.where((long[bad] > 0.1)[:, None], way[bad] / np.maximum(long[bad], 1e-9)[:, None], (0.0, 1.0, 0.0))
            start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
            data[start:start + way.nbytes] = way.astype('<f4').tobytes()


def told_by(number):
    """Ce que les scripts de l'élément disent de ses choix : {'element', 'choix': {k: (titre, texte)}}."""
    told = None
    for shop in SHOPS:
        for path in sorted(glob.glob(os.path.join(HERE, shop, 'e%s_*.py' % number))):
            sys.path[:0] = [os.path.join(HERE, s) for s in SHOPS if s != 'armes' or shop == 'armes']
            sheet = importlib.import_module(os.path.basename(path)[:-3]).CHOIX
            told = told or {'element': sheet['element'], 'choix': {}}
            told['choix'].update({k: (c['titre'], c.get('texte', '')) for k, c in sheet['choix'].items()})
    return told


def keep(source, path, told=None):
    """Range source (sans « .glb ») dans path ; told : ce que l'on sait de plus de lui (titre, texte…)."""
    about, data = read(source + '.glb')
    card = json.load(open(source + '.json')) if os.path.exists(source + '.json') else {}
    straighten(about, data)
    if 'stance' in card:
        stand(about, card['stance'])
    elif any(n.get('name') in ('torse', 'botte', 'tete') for n in about['nodes']):
        upright(about, card.get('paires', False))
    pictures = Pictures(about, data)
    if 'paints' in card:
        about['materials'] = [tiled(m, card, pictures) for m in about['materials']]
        seen = {k: card[k] for k in ('lights', 'flames', 'smokes', 'boite') if card.get(k)}
    else:
        own = pictures.texture(source + '.png')
        about['materials'] = [painted(m, card, own) for m in about['materials']]
        seen = {k: card[k] for k in ('element', 'titre', 'texte', 'pose', 'tete', 'rayon', 'tour', 'aisselle') if card.get(k)}
    if any('extensions' in m for m in about['materials']):
        about['extensionsUsed'] = sorted({*about.get('extensionsUsed', []), 'KHR_materials_emissive_strength'})
    for key in ('images', 'textures', 'samplers'):
        if not about[key]:
            del about[key]
    about['asset']['generator'] = 'tools/concepts/ia/garder.py'
    about['scenes'][about.get('scene', 0)]['extras'] = {**seen, **(told or {})}
    write(path, about, data)
    return sum(about['accessors'][p['indices']]['count'] // 3 for m in about['meshes'] for p in m['primitives'])


def main(argv):
    source, out = argv[1:3]
    wanted = argv[3:]
    os.makedirs(out, exist_ok=True)
    known = {}
    for file in sorted(os.listdir(source)):
        name = file[:-4]
        if file.endswith('.glb') and re.match(r'\d+-\d', name) and (not wanted or any(name == w or name.startswith(w + '-') for w in wanted)):
            number, choice = re.match(r'(\d+)-(\d)', name).groups()
            if number not in known:
                known[number] = told_by(number)
            told = {'numero': name}
            if known[number]:
                told.update(element=known[number]['element'], titre=known[number]['choix'][int(choice)][0], texte=known[number]['choix'][int(choice)][1])
            count = keep(os.path.join(source, name), os.path.join(out, file), told)
            print('%s : %d triangles, %.1f Mo' % (name, count, os.path.getsize(os.path.join(out, file)) / 1e6), flush=True)


if __name__ == '__main__':
    main(sys.argv)
