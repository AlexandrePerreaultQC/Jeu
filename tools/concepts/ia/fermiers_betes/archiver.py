"""Garde les animaux proposés (134 à 136) comme ../garder.py garde tout le reste, mais assemblés : chaque pièce à sa place.

python archiver.py <dossier des modèles> <dossier de sortie> [clé, …]
Le .glb s'ouvre sur l'animal au repos, à sa taille ; un oiseau y est aussi en vol, à côté, pour garder ses ailes ouvertes.
Les pivots et toutes les poses sont écrits dans les « extras » de la scène.
"""
import copy
import json
import os
import re
import sys

ARGS = sys.argv[1:]                                                  # avant commun.py, qui réécrit sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), HERE]

import garder  # noqa: E402

garder.SHOPS = ('fermiers_betes',)
A_COTE = ('plane', 'plat', 'ailes')                                  # la pose montrée à côté
ECART = 2.2                                                          # à combien de longueurs de lui


def matrice(n):
    """Une pose de la fiche (3 x 3 en lignes, puis la place) en matrice glTF, en colonnes."""
    return [n[0], n[3], n[6], 0.0, n[1], n[4], n[7], 0.0, n[2], n[5], n[8], 0.0, n[9], n[10], n[11], 1.0]


def assembler(path, name, card):
    """Range les pièces de ce .glb à leur place ; à côté, la pose qui montre celles que l'on ne voit pas au repos (les ailes ouvertes)."""
    about, data = garder.read(path)
    pieces = {node['name'].removeprefix(name + '_'): node['mesh'] for node in about['nodes'] if 'mesh' in node}
    size, poses = float(card.get('taille', 1.0)), card.get('poses', {})
    nodes, tops, left = [], [], set(pieces)

    def ranger(pose, places, aside):
        children = []
        for key, at in places.items():
            part, _, side = key.partition(':')
            if part not in pieces:
                sys.exit('%s : la fiche parle de « %s », absent du modèle' % (name, part))
            left.discard(part)
            nodes.append({'name': part + ('_' + side if side else ''), 'mesh': pieces[part], 'matrix': [round(float(v), 6) for v in matrice(at)]})
            children.append(len(nodes) - 1)
        nodes.append({'name': name + ('' if pose == 'repos' else '_' + pose), 'children': children, 'scale': [size] * 3, 'translation': [aside, 0.0, 0.0]})
        tops.append(len(nodes) - 1)

    ranger('repos', card['repos'], 0.0)
    if left:
        pose = next((p for p in A_COTE if p in poses and left <= set(poses[p])), None)
        if pose is None:
            sys.exit('%s : pièces jamais montrées : %s' % (name, ', '.join(sorted(left))))
        ranger(pose, poses[pose], ECART * size)
    extras = copy.deepcopy(about['scenes'][about.get('scene', 0)].get('extras', {}))
    extras.update(repos=card['repos'], poses=poses, taille=size)
    about.update(nodes=nodes, scenes=[{'name': name, 'nodes': tops, 'extras': extras}], scene=0)
    garder.write(path, about, data)


def main():
    source, out = (os.path.abspath(p) for p in ARGS[:2])
    wanted = ARGS[2:]
    os.makedirs(out, exist_ok=True)
    known = {}
    for file in sorted(os.listdir(source)):
        name = file[:-4]
        if not file.endswith('.glb') or not re.match(r'\d+-\d', name) or wanted and not any(name == w or name.startswith(w + '-') for w in wanted):
            continue
        number, choice = re.match(r'(\d+)-(\d)', name).groups()
        if number not in known:
            known[number] = garder.told_by(number)
        card = json.load(open(os.path.join(source, name + '.json')))
        told = {'numero': name, 'element': known[number]['element'], 'choix': known[number]['choix'][int(choice)][0], 'titre': card['titre'], 'texte': card['texte']}
        path = os.path.join(out, file)
        count = garder.keep(os.path.join(source, name), path, told)
        assembler(path, name, card)
        print('%s : %d triangles, %.1f Mo' % (name, count, os.path.getsize(path) / 1e6), flush=True)


if __name__ == '__main__':
    main()
