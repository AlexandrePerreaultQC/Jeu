"""Réunit les modèles choisis par Alexandre (29 déc. 2026) en familles du jeu, un seul modèle et une seule image chacune :
« armes » (les armes et le butin à ramasser) et « coffres ».

  python integrer.py <dossier des modèles> <dossier de sortie> [famille…]
  godot --headless --path . -s tools/blender/graver.gd -- --depuis=<dossier de sortie> --seulement=armes,coffres

Les modèles : NN-k.glb et NN-k.png des scripts eNN, ou les .glb gardés à côté des planches (garder.py), qui portent leur
image. Changer une arme : changer sa ligne dans FAMILIES. Python, numpy et pillow suffisent."""
import glob
import io
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

SIDE = 2048                          # l'image commune
CELL = 512                           # la place d'une arme dans cette image ; HALF : d'une petite
HALF = CELL // 2
WHOLE = CELL * 2                     # … et d'un coffre
# Famille -> modèle choisi : [sa place dans l'image (colonne et rangée, comptées dans sa taille), sa taille,
# {pièce du modèle: nom dans le jeu (loot_view.gd, chest_view.gd)}].
ARMS = {
    '52-1': [(0, 0), CELL, {'epee': 'epee'}],
    '53-1': [(1, 0), CELL, {'epee_seigneur': 'epee_seigneur'}],
    '54-1': [(2, 0), CELL, {'hache': 'hache'}],
    '55-1': [(3, 0), CELL, {'masse': 'masse'}],
    '56-1': [(0, 1), CELL, {'lance': 'lance'}],
    '57-1': [(1, 1), CELL, {'marteau': 'marteau'}],
    '58-1': [(2, 1), CELL, {'hallebarde': 'hallebarde'}],
    '59-1': [(3, 1), CELL, {'sabre': 'sabre'}],
    '61-1': [(0, 2), CELL, {'arbalete': 'arbalete'}],
    '63-1': [(1, 2), CELL, {'luth': 'luth'}],
    '63-2': [(2, 2), CELL, {'luth': 'luth_bourgs'}],
    '64-1': [(3, 2), CELL, {'bouclier': 'bouclier_1'}],
    '65-1': [(0, 3), CELL, {'bouclier': 'bouclier_2'}],
    '66-1': [(1, 3), CELL, {'carquois': 'carquois', 'fleche': 'fleche', 'carreau': 'carreau'}],
    '51-1': [(4, 6), HALF, {'dague': 'dague'}],
    '60-1': [(5, 6), HALF, {'arc': 'arc'}],
    '62-2': [(4, 7), HALF, {'longue_vue': 'longue_vue'}],
    # Le butin qui se ramasse ; la dernière petite place, (7, 7), attend le fagot de flèches.
    '78-2': [(5, 7), HALF, {'potion': 'potion'}],
    '76-1': [(6, 6), HALF, {'bandage': 'bandage'}],
    '77-1': [(7, 6), HALF, {'nourriture': 'nourriture'}],
    '79-4': [(6, 7), HALF, {'ame': 'ame'}],
}
# Un par style de lieu (src/world/island_styles.gd) ; la quatrième place est libre.
CHESTS = {'80-%d' % k: [((k - 1) % 2, (k - 1) // 2), WHOLE, {'coffre': 'coffre_%d' % k, 'couvercle': 'couvercle_%d' % k}] for k in (1, 2, 3)}
FAMILIES = {'armes': ARMS, 'coffres': CHESTS}
# Pièce faite de plusieurs autres, chacune à sa place : fermé, un coffre se dessine d'un seul coup.
JOINED = {'coffres': {'coffre_ferme_%d' % k: {'coffre_%d' % k: (0, 0, 0), 'couvercle_%d' % k: (0, 0.400, 0.305)} for k in (1, 2, 3)}}
KINDS = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}
WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def read(path):
    with open(path, 'rb') as f:
        f.read(12)
        size, _ = struct.unpack('<I4s', f.read(8))
        about = json.loads(f.read(size))
        size, _ = struct.unpack('<I4s', f.read(8))
        return about, f.read(size)


def table(about, data, at):
    a = about['accessors'][at]
    start = about['bufferViews'][a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(data, KINDS[a['componentType']], a['count'] * WIDE[a['type']], start).reshape(-1, WIDE[a['type']])


def found(source, name):
    number = name.split('-')[0]
    for pattern in ('%s.glb' % name, '%s/%s.glb' % (number, name), '%s-*/%s.glb' % (number, name)):
        at = sorted(glob.glob(os.path.join(source, pattern)))
        if at:
            return at[0]
    sys.exit('%s : modèle introuvable dans %s' % (name, source))


def picture(path, about, data):
    """L'image d'un modèle : à côté de lui, ou dedans."""
    beside = path[:-4] + '.png'
    if os.path.exists(beside):
        return Image.open(beside).convert('RGB')
    view = about['bufferViews'][about['images'][0]['bufferView']]
    return Image.open(io.BytesIO(data[view.get('byteOffset', 0):view.get('byteOffset', 0) + view['byteLength']])).convert('RGB')


def gather(source, out, family):
    sheet = Image.new('RGB', (SIDE, SIDE), (90, 90, 95))
    body, parts, views, accessors, materials = bytearray(), {}, [], [], []

    def store(values, kind, target, bounds=False):
        body.extend(b'\0' * (-len(body) % 4))
        views.append({'buffer': 0, 'byteOffset': len(body), 'byteLength': values.nbytes, 'target': target})
        body.extend(values.tobytes())
        a = {'bufferView': len(views) - 1, 'componentType': 5125 if target == 34963 else 5126, 'count': len(values), 'type': kind}
        if bounds:
            a.update(min=values.min(0).tolist(), max=values.max(0).tolist())
        accessors.append(a)
        return len(accessors) - 1

    for name, (cell, size, pieces) in FAMILIES[family].items():
        path = found(source, name)
        about, data = read(path)
        corner = np.array(cell) * size
        sheet.paste(picture(path, about, data).resize((size, size), Image.LANCZOS), tuple(int(c) for c in corner))
        for node in about['nodes']:
            if node.get('name') not in pieces:
                continue
            made = parts.setdefault(pieces[node['name']], [])
            for p in about['meshes'][node['mesh']]['primitives']:
                material = about['materials'][p['material']]['name']
                if material not in materials:
                    materials.append(material)
                uv = np.clip(table(about, data, p['attributes']['TEXCOORD_0']), 0.5 / size, 1 - 0.5 / size)
                made.append({'attributes': {
                    'POSITION': store(table(about, data, p['attributes']['POSITION']).astype('<f4'), 'VEC3', 34962, True),
                    'NORMAL': store(table(about, data, p['attributes']['NORMAL']).astype('<f4'), 'VEC3', 34962),
                    'TEXCOORD_0': store(((corner + uv * size) / SIDE).astype('<f4'), 'VEC2', 34962)},
                    'indices': store(table(about, data, p['indices']).astype('<u4'), 'SCALAR', 34963), 'material': materials.index(material)})
        missing = set(pieces.values()) - set(parts)
        if missing:
            sys.exit('%s : il manque %s' % (name, ', '.join(sorted(missing))))
    for name, places in JOINED.get(family, {}).items():
        parts[name] = []
        for part, place in places.items():
            for p in parts[part]:
                a, view = accessors[p['attributes']['POSITION']], views[accessors[p['attributes']['POSITION']]['bufferView']]
                at = np.frombuffer(bytes(body), '<f4', a['count'] * 3, view['byteOffset']).reshape(-1, 3) + np.array(place, '<f4')
                parts[name].append({**p, 'attributes': {**p['attributes'], 'POSITION': store(at.astype('<f4'), 'VEC3', 34962, True)}})
    about = {'asset': {'version': '2.0', 'generator': 'tools/concepts/ia/armes/integrer.py'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(parts)))}],
             'nodes': [{'name': n, 'mesh': k} for k, n in enumerate(parts)], 'meshes': [{'name': n, 'primitives': p} for n, p in parts.items()],
             'materials': [{'name': m} for m in materials], 'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength': len(body)}]}
    text = json.dumps(about, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    body.extend(b'\0' * (-len(body) % 4))
    with open(os.path.join(out, family + '.glb'), 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(body)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(body), b'BIN\0') + body)
    sheet.save(os.path.join(out, family + '.png'))
    for n, p in parts.items():
        print('%-14s %6d triangles' % (n, sum(accessors[q['indices']]['count'] // 3 for q in p)))


if __name__ == '__main__':
    os.makedirs(sys.argv[2], exist_ok=True)
    for family in sys.argv[3:] or FAMILIES:
        gather(sys.argv[1], sys.argv[2], family)
