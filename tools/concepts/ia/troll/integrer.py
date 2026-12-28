"""Met un troll d'Opus (construit en mode « leger ») dans les sources du jeu, sous ses noms à lui.

python opus_1.py <copie du jeu> <dossier> leger            (1 : mousse, 2 : epaves, 3 : clochers)
python integrer.py <dossier> <mousse|epaves|clochers> <copie du jeu>
godot --headless --path . -s tools/blender/graver.gd -- --seulement=troll_<thème>,massue_<thème>
"""
import json
import os
import shutil
import struct
import sys

SOURCE, THEME, GAME = sys.argv[1], sys.argv[2], sys.argv[3]
STYLE = os.path.join(GAME, 'assets/style')
# Fichier d'Opus -> (famille du jeu, noms des pièces)
FAMILIES = {
    'monstres': ('troll_' + THEME, {p: p.replace('troll', 'troll_' + THEME) for p in ('troll_corps', 'troll_bras', 'troll_jambe')}),
    'armes': ('massue_' + THEME, {'massue_troll': 'massue_' + THEME}),
}


def rename(source, dest, names):
    """Recopie un .glb en renommant ses objets ; la géométrie n'est pas touchée."""
    with open(source, 'rb') as f:
        data = f.read()
    length = struct.unpack_from('<I', data, 12)[0]
    doc = json.loads(data[20:20 + length])
    for node in doc['nodes']:
        node['name'] = names[node['name']]  # une pièce inattendue arrête tout
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    rest = data[20 + length:]
    with open(dest, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 20 + len(text) + len(rest)))
        f.write(struct.pack('<I4s', len(text), b'JSON') + text + rest)


for name, (family, names) in FAMILIES.items():
    rename(os.path.join(SOURCE, name + '.glb'), os.path.join(STYLE, family + '.glb'), names)
    shutil.copyfile(os.path.join(SOURCE, name + '.png'), os.path.join(STYLE, family + '.png'))
    print(family, sorted(names.values()))
