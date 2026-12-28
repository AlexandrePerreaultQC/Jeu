"""Prépare pour graver.gd les bêtes choisies par Alexandre, construites en mode « leger » (finir.sh),
sous le nom de leur race (src/creatures/breeds.gd). Pour une monture, donne aussi les couleurs moyennes
de sa robe et de ses crins, à recopier dans src/view/breed_looks.gd.

python integrer.py <dossier des modèles légers> <dossier de sortie> [numéros...]
godot --headless --path . -s tools/blender/graver.gd -- --depuis=<dossier de sortie> --seulement=<races>
"""
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

SOURCE, OUT, ONLY = sys.argv[1], sys.argv[2], sys.argv[3:]
CHOSEN = {  # choix d'Alexandre -> race
    '26.1': 'lapin_garenne', '27.1': 'renard_bruyeres', '28.1': 'cerf_futaies', '29.1': 'sanglier_solitaire',
    '30.1': 'loup_gris', '30.2': 'loup_enchaine', '31.1': 'ours_balafre', '31.3': 'ours_pierres',
    '32.1': 'chauve_rousse', '32.2': 'chauve_vampire', '32.3': 'chauve_veilleuse',
    '33.1': 'araignee_roches', '33.2': 'araignee_verre', '34.1': 'mere_oeufs', '34.2': 'mere_voilee', '34.3': 'mere_champignons',
    '35.1': 'poney_colporteur', '35.2': 'poney_mine', '36.1': 'cheval_labours', '36.2': 'cheval_raid',
    '37.1': 'coursier_jarl', '37.3': 'coursier_cimes', '38.1': 'destrier_braise', '38.3': 'destrier_parade',
}
MOUNTS = range(35, 39)  # numéros des montures
# Montures : ces matières prennent la robe et les crins choisis par le cavalier (ZONES de graver.gd) ;
# celle du pied est à part, pour que la corne du sabot garde sa couleur.
COAT, MANE = ('pelage', 'poil', 'oreille_poil'), ('criniere', 'natte')
SIDE = 1024  # côté de l'image recopiée ; graver.gd la réduit encore


def material(name, mount):
    if mount and name.startswith(COAT):
        return ('sabot_' if name.endswith('_pied') else 'robe_') + name
    if mount and name.startswith(MANE):
        return 'crins_' + name
    return name


def rename(source, dest, breed, mount):
    """Recopie un .glb en renommant ses pièces et ses matières ; la géométrie n'est pas touchée."""
    with open(source, 'rb') as f:
        data = f.read()
    length = struct.unpack_from('<I', data, 12)[0]
    doc = json.loads(data[20:20 + length])
    old = os.path.commonprefix([node['name'] for node in doc['nodes']]).rpartition('_')[0]  # « betes » de « betes_corps »
    assert old, 'pièces sans nom de famille'
    for node in doc['nodes']:
        node['name'] = breed + node['name'][len(old):]
    for mat in doc['materials']:
        mat['name'] = material(mat['name'], mount)
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    rest = data[20 + length:]
    with open(dest, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 20 + len(text) + len(rest)))
        f.write(struct.pack('<I4s', len(text), b'JSON') + text + rest)


TYPES = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def average(model, picture, zones=('robe', 'crins'), samples=4000):
    """Couleur moyenne, à la surface de la bête, des matières de chaque zone."""
    with open(model, 'rb') as f:
        data = f.read()
    length = struct.unpack_from('<I', data, 12)[0]
    doc, body = json.loads(data[20:20 + length]), data[28 + length:]
    image = np.asarray(Image.open(picture).convert('RGB'), float) / 255
    side = np.array([image.shape[1], image.shape[0]])

    def read(index):
        a = doc['accessors'][index]
        view = doc['bufferViews'][a['bufferView']]
        start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(body, TYPES[a['componentType']], a['count'] * WIDE[a['type']], start).reshape(-1, WIDE[a['type']])
    rnd, total = np.random.default_rng(1), {zone: np.zeros(4) for zone in zones}
    for part in (part for mesh in doc['meshes'] for part in mesh['primitives']):
        zone = doc['materials'][part['material']]['name'].split('_')[0]
        if zone in total:
            at, uv, faces = read(part['attributes']['POSITION']), read(part['attributes']['TEXCOORD_0']), read(part['indices']).reshape(-1, 3)
            area = np.linalg.norm(np.cross(at[faces[:, 1]] - at[faces[:, 0]], at[faces[:, 2]] - at[faces[:, 0]]), axis=1) / 2
            pick = rnd.choice(len(faces), samples, p=area / area.sum())
            spot = (uv[faces[pick]] * rnd.dirichlet((1, 1, 1), samples)[:, :, None]).sum(1)
            x, y = np.clip((spot * side).astype(int), 0, side - 1).T
            total[zone] += area.sum() * np.append(image[y, x].mean(0), 1)
    return {zone: tuple(float(v) for v in np.round(t[:3] / t[3], 3)) for zone, t in total.items() if t[3]}


os.makedirs(OUT, exist_ok=True)
for number, breed in CHOSEN.items():
    if ONLY and number not in ONLY:
        continue
    folder = os.path.join(SOURCE, number)
    name = next(n for n in ('betes', 'monstres') if os.path.exists(os.path.join(folder, n + '.glb')))
    mount = int(number.split('.')[0]) in MOUNTS
    model, picture = (os.path.join(OUT, breed + end) for end in ('.glb', '.png'))
    rename(os.path.join(folder, name + '.glb'), model, breed, mount)
    Image.open(os.path.join(folder, name + '.png')).convert('RGB').resize((SIDE, SIDE), Image.LANCZOS).save(picture)
    print(number, breed, average(model, picture) if mount else '')
