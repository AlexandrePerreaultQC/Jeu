"""Prépare pour graver.gd les gens choisis par Alexandre (src/creatures/folk.gd), construits en mode
« leger » : chaque pièce prend le nom de son modèle.

python gens.py <dossier des modèles> <dossier de sortie> [numéros...]
godot --headless --path . -s tools/blender/graver.gd -- --depuis=<dossier de sortie> --seulement=<modèles>

Un modèle = un corps (glb, png et json du même nom) et, à côté, ce qu'il tient (« arme », « bouclier »),
rangé à part avec sa propre image : <modèle>_arme et <modèle>_ecu."""
import json
import os
import struct
import sys

from PIL import Image

SOURCE, OUT, ONLY = sys.argv[1], sys.argv[2], sys.argv[3:]
# Les cotes qui changent d'un corps à l'autre (joints_of dans soft_joints.gd ; GOBLIN dans folk_looks.gd).
GOBELIN = {'coude': -0.28, 'main': [0, -0.33, -0.02], 'cou': [1.20, 1.26]}      # son menton pend devant sa poitrine
CHOSEN = {  # choix d'Alexandre : numéro -> (modèle, son corps dans le dossier des modèles, ses cotes)
    '11.1': ('garde_braises', '11-1/corps', {}),
    '12.1': ('garde_routier', '12-1/corps', {}),
    '13.1': ('seigneur_noir', '13-1/corps', {'cape': True}),
    '14.1': ('bandit_embusque', '14-1/corps', {}),
    '14.3': ('bandit_gibet', '14-3/corps', {'bras_nus': True}),
    '15.1': ('chef_ronce', '15-1/corps', {'cape': True}),
    '15.2': ('chef_suaire', '15-2/corps', {'cape': True}),
    '16.1': ('naufrageur_feux', '16-1/corps', {}),
    '16.2': ('naufrageur_cloche', '16-2/corps', {}),
    '16.3': ('naufrageur_requins', '16-3/corps', {}),
    '17.2': ('maitre_baudroie', '17-2/corps', {}),
    '17.3': ('maitre_baleinier', '17-3/corps', {}),
    '18.1a': ('gobelin_houppe', '18-1a/corps', GOBELIN),
    '18.1b': ('gobelin_couteaux', '18-1b/corps', GOBELIN),
    '18.2': ('gobelin_champignons', '18-2/corps', GOBELIN),
    '19.1': ('gobelin_fourchettes', '19-1/corps', GOBELIN),
    '20.1': ('roi_casserole', '20-1/corps', {**GOBELIN, 'cape': True}),
    '20.2': ('vieille_amanite', '20-2/corps', GOBELIN),
}
HELD = {'arme': 'arme', 'bouclier': 'ecu'}      # fichier à côté du corps -> fin du nom dans le jeu
RENAMED = {'poing_d': 'poing', 'bas': 'bassin', 'arme': '', 'bouclier': ''}
SIDE = 1024  # côté le plus grand de l'image recopiée ; graver.gd la réduit encore


def rename(source, dest, model):
    """Recopie un .glb en renommant ses pièces ; la géométrie n'est pas touchée."""
    with open(source, 'rb') as f:
        data = f.read()
    length = struct.unpack_from('<I', data, 12)[0]
    doc = json.loads(data[20:20 + length])
    for node in doc['nodes']:
        node['name'] = '_'.join(filter(None, (model, RENAMED.get(node['name'], node['name']))))
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    rest = data[20 + length:]
    with open(dest, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 20 + len(text) + len(rest)))
        f.write(struct.pack('<I4s', len(text), b'JSON') + text + rest)


def copy(source, model):
    rename(source + '.glb', os.path.join(OUT, model + '.glb'), model)
    image = Image.open(source + '.png').convert('RGB')
    side = min(SIDE, image.width)
    image.resize((side, side), Image.LANCZOS).save(os.path.join(OUT, model + '.png'))


os.makedirs(OUT, exist_ok=True)
for number, (model, body, sizes) in CHOSEN.items():
    if ONLY and number not in ONLY:
        continue
    source = os.path.join(SOURCE, body)
    copy(source, model)
    joints = json.load(open(source + '.json')) if os.path.exists(source + '.json') else {}
    joints.update(sizes)
    json.dump(joints, open(os.path.join(OUT, model + '.json'), 'w'))
    held = [name for name in HELD if os.path.exists(os.path.join(os.path.dirname(source), name + '.glb'))]
    for name in held:
        copy(os.path.join(os.path.dirname(source), name), '%s_%s' % (model, HELD[name]))
    print(number, model, *held)
