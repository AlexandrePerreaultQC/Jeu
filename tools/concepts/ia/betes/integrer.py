"""Prépare pour graver.gd les bêtes choisies par Alexandre, construites en mode « leger » (finir.sh),
sous le nom de leur race (src/creatures/breeds.gd).

python integrer.py <dossier des modèles légers> <dossier de sortie> [numéros...]
godot --headless --path . -s tools/blender/graver.gd -- --depuis=<dossier de sortie> --seulement=<races>
"""
import json
import os
import struct
import sys

from PIL import Image

SOURCE, OUT, ONLY = sys.argv[1], sys.argv[2], sys.argv[3:]
CHOSEN = {  # choix d'Alexandre -> race
    '26.1': 'lapin_garenne', '27.1': 'renard_bruyeres', '28.1': 'cerf_futaies', '29.1': 'sanglier_solitaire',
    '30.1': 'loup_gris', '30.2': 'loup_enchaine', '31.1': 'ours_balafre', '31.3': 'ours_pierres',
    '32.1': 'chauve_rousse', '32.2': 'chauve_vampire', '32.3': 'chauve_veilleuse',
    '33.1': 'araignee_roches', '33.2': 'araignee_verre', '34.1': 'mere_oeufs', '34.2': 'mere_voilee', '34.3': 'mere_champignons',
    '35.1': 'poney_colporteur', '35.2': 'poney_mine', '36.1': 'cheval_labours', '36.2': 'cheval_raid',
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


os.makedirs(OUT, exist_ok=True)
for number, breed in CHOSEN.items():
    if ONLY and number not in ONLY:
        continue
    folder = os.path.join(SOURCE, number)
    name = next(n for n in ('betes', 'monstres') if os.path.exists(os.path.join(folder, n + '.glb')))
    rename(os.path.join(folder, name + '.glb'), os.path.join(OUT, breed + '.glb'), breed, int(number.split('.')[0]) in MOUNTS)
    Image.open(os.path.join(folder, name + '.png')).convert('RGB').resize((SIDE, SIDE), Image.LANCZOS).save(os.path.join(OUT, breed + '.png'))
    print(number, breed)
