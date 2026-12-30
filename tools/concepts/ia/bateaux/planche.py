"""Photographie les trois choix d'un élément de ce dossier (photo.gd), puis monte sa planche, comme ../village/planche.py.
python planche.py <script eNNN_nom> <dossier des modèles> <dossier des planches> [choix,…] [brouillon] [monter] [vues=nom,…]
JEU : le jeu où prendre les photos (par défaut celui-ci ; une copie importée convient)."""
import importlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../village'), os.path.join(HERE, '../armes')]
_spec = importlib.util.spec_from_file_location('planche_village', os.path.join(HERE, '../village/planche.py'))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)
A = P.A
JEU = os.environ.get('JEU', A.GAME)
ICI = 'tools/concepts/ia/bateaux/photo.gd'


def shoot(photos, where, parts=2):
    """Les photos du jeu (« ile ») se font dans une seule partie de Godot, celles de l'atelier dans une autre."""
    if os.path.abspath(JEU) != os.path.abspath(A.GAME):
        os.makedirs(os.path.dirname(os.path.join(JEU, ICI)), exist_ok=True)
        shutil.copy(os.path.join(HERE, 'photo.gd'), os.path.join(JEU, ICI))
    lots = [[p for p in photos if 'ile' in p], [p for p in photos if 'ile' not in p]]
    runs = []
    for q, mine in enumerate(lots):
        if not mine:
            continue
        path = os.path.join(where, 'plan%d.json' % q)
        json.dump({'cour': P.COUR, 'images': P.IMAGES, 'photos': mine, **({'pre': P.PRE} if os.path.exists(P.PRE + '/pre.json') else {})}, open(path, 'w'))
        for p in mine:
            if os.path.exists(p['out']):
                os.remove(p['out'])
        runs.append(subprocess.Popen(['xvfb-run', '-a', 'timeout', '-k', '3', '900', 'godot', '--audio-driver', 'Dummy', '--rendering-driver', 'opengl3', '--path', JEU, '-s', ICI, '--', path],
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    for run in runs:
        said = run.communicate()[0]
        bad = [l for l in said.splitlines() if ('ERROR' in l or 'at:' in l) and 'vsync' not in l.lower() and 'V-Sync' not in l]
        if bad:
            print('\n'.join(bad[:12]))
    missing = [p['out'] for p in photos if not os.path.exists(p['out'])]
    if missing:
        print('manque :', missing)


def aujourdhui(mod, shots, scale=None):
    """La dernière rangée de la planche : ce que le jeu montre aujourd'hui, aux mêmes vues. VUES['aujourdhui'] = (hauteur, [photo…]). Rend (x, largeur, hauteur, chemin, photo)."""
    if 'aujourdhui' not in mod.VUES:
        return []
    tall, row = mod.VUES['aujourdhui']
    total, room, x, out = sum(p.get('large', 1.0) for p in row), P.WIDE - P.GAP * (len(row) - 1), 0, []
    for j, p in enumerate(row):
        wide = int(round(room * p.get('large', 1.0) / total)) if j < len(row) - 1 else P.WIDE - x
        out.append((x, wide, tall, os.path.join(shots, '%s-jeu%d.png' % (mod.CHOIX['numero'], j)), p))
        x += wide + P.GAP
    return out


def bas_de_planche(path, mod, shots):
    """Ajoute cette rangée sous la planche déjà montée."""
    rang = aujourdhui(mod, shots)
    if not rang:
        return
    top, line = P.Image.open(path).convert('RGB'), 62
    sheet = P.Image.new('RGB', (top.width, top.height + line + rang[0][2]), A.PAPER)
    sheet.paste(top, (0, 0))
    draw = P.ImageDraw.Draw(sheet)
    draw.rectangle((0, top.height, top.width, top.height + line), fill=A.BAND)
    draw.text((28, top.height + line // 2), "Aujourd'hui dans le jeu", font=A.font(31), fill=A.INK, anchor='lm')
    for x, wide, tall, shot, p in rang:
        sheet.paste(P.laid(shot, (wide, tall)), (x, top.height + line))
    sheet.save(path, quality=90)
    print(path, sheet.size)


def main(argv):
    choices = [int(k) for k in argv[4].split(',')] if len(argv) > 4 and argv[4][0].isdigit() else [1, 2, 3]
    scale = 1 if 'brouillon' in argv else 2
    mod = importlib.import_module(argv[1])
    models, dest = os.path.abspath(argv[2]), os.path.abspath(argv[3])
    shots = os.path.join(models, 'photos')
    os.makedirs(shots, exist_ok=True)
    photos = P.plan(mod, models, shots, choices, scale) + [{**{k: v for k, v in p.items() if k != 'large'}, 'out': shot, 'size': [wide * scale, tall * scale]} for x, wide, tall, shot, p in aujourdhui(mod, shots)]
    for p in photos:                                                                          # « autre » : le modèle d'à côté, « {k} » dit lequel
        for key in ('avec', 'gens'):
            if key in p:
                k = os.path.basename(p['out']).split('_')[0]
                p[key] = json.loads(json.dumps(p[key]).replace('{modele}', os.path.join(models, k + '.json')))
    only = [a.split('=')[1].split(',') for a in argv if a.startswith('vues=')]
    if 'monter' not in argv:
        shoot([p for p in photos if not only or any(p['out'].endswith('_%s.png' % n) for n in only[0])], shots)
    if not only:
        bas_de_planche(P.board(mod, shots, dest, choices), mod, shots)


if __name__ == '__main__':
    main(sys.argv)
