"""Photographie les trois choix d'un élément du village (photo.gd), puis monte sa planche, comme ../armes/planche.py.
python planche.py <script eNN_nom> <dossier des modèles> <dossier des planches> [choix,…] [brouillon]
Le script dit ses vues : VUES = {'jeu': photo de ce que le jeu montre aujourd'hui (ou {'image': fichier} si elle est déjà prise), 'rangs': [(hauteur, [photo…]), …]} ;
une photo : les clés de photo.gd, plus 'large' (sa part de la rangée) ; un choix peut avoir ses propres 'vues'."""
import importlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../armes')]

from PIL import Image, ImageDraw, ImageOps  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location('planche_armes', os.path.join(HERE, '../armes/planche.py'))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)
WIDE, GAP = A.WIDE, A.GAP
COUR, IMAGES = os.environ.get('COUR', '/tmp/w/cour'), os.environ.get('IMAGES', '/tmp/w/images')
PRE = os.environ.get('PRE', '/tmp/w/pre')                                                      # le pré de ../nature/pre.py, s'il est fait


def plan(mod, models, shots, choices, scale):
    n, out = mod.CHOIX['numero'], []
    for k in choices:
        for _, _, wide, tall, name, p in A.rangees(mod, k):
            base = {} if 'decor' in p else {'modele': os.path.join(models, '%s-%d.json' % (n, k))}
            out.append({**base, **{q: v for q, v in p.items() if q != 'large'}, 'out': os.path.join(shots, '%s-%d_%s.png' % (n, k, name)), 'size': [int(wide * scale), int(tall * scale)]})
    if os.path.exists(mod.VUES.get('jeu', {}).get('image', '')):
        ImageOps.fit(Image.open(mod.VUES['jeu']['image']).convert('RGB'), (760, 380), Image.LANCZOS).save(os.path.join(shots, '%s-actuel.png' % n))
    elif mod.VUES.get('jeu') and 'image' not in mod.VUES['jeu']:
        out.append({'marge': 1.06, 'cap': 25, 'plongee': 12, **mod.VUES['jeu'], 'out': os.path.join(shots, '%s-actuel.png' % n), 'size': [760 * scale, 380 * scale]})
    return out


def shoot(photos, where, parts=3):
    """Les photos se partagent entre quelques parties de Godot, chacune la sienne : c'est le démarrage et le dessin qui coûtent."""
    parts = max(1, min(parts, len(photos) // 3))
    runs = []
    for q in range(parts):
        mine = photos[q::parts]
        path = os.path.join(where, 'plan%d.json' % q)
        json.dump({'cour': COUR, 'images': IMAGES, 'photos': mine, **({'pre': PRE} if os.path.exists(PRE + '/pre.json') else {})}, open(path, 'w'))
        for p in mine:
            if os.path.exists(p['out']):
                os.remove(p['out'])
        runs.append(subprocess.Popen(['xvfb-run', '-a', 'timeout', '-k', '3', '280', 'godot', '--audio-driver', 'Dummy', '--rendering-driver', 'opengl3', '--path', A.GAME,
                                      '-s', 'tools/concepts/ia/village/photo.gd', '--', path], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    for run in runs:
        said = run.communicate()[0]
        bad = [l for l in said.splitlines() if ('ERROR' in l or 'at:' in l) and 'vsync' not in l.lower() and 'V-Sync' not in l]
        if bad:
            print('\n'.join(bad[:10]))
    missing = [p['out'] for p in photos if not os.path.exists(p['out'])]
    if missing:
        print('manque :', missing)


def laid(path, size):
    """Une photo sur l'ardoise : l'ombre au sol est déjà dans la photo."""
    im = Image.open(path).convert('RGBA').resize(size, Image.LANCZOS)
    back = A.backdrop(size).convert('RGBA')
    back.alpha_composite(im)
    return back.convert('RGB')


def board(mod, shots, dest, choices):
    v, c = mod.VUES, mod.CHOIX
    n = c['numero']
    head, line = 104, 62
    row = line + sum(h + GAP for h, _ in v['rangs'])
    sheet = Image.new('RGB', (WIDE, head + row * len(choices)), A.PAPER)
    draw = ImageDraw.Draw(sheet)
    title = '%d. %s : trois choix' % (n, c['element'])
    if min(choices) > 3 and 'suite' in c:                                                       # une seconde série de choix
        title = '%d. %s' % (n, c['suite'])
    if len(choices) == 1 and 'entete' in c['choix'][choices[0]]:                                # une planche pour un seul choix
        title = c['choix'][choices[0]]['entete']
    draw.text((28, head // 2), title, font=A.fitted(draw, title, 1300, 50), fill=A.INK, anchor='lm')
    now = os.path.join(shots, '%s-actuel.png' % n)
    if os.path.exists(now):
        w, h = 196, 98
        draw.text((WIDE - w - 24, head // 2), "dans le jeu aujourd'hui", font=A.font(24, False), fill=A.SOFT, anchor='rm')
        sheet.paste(laid(now, (w, h)), (WIDE - w - 4, 3))
    y = head
    for k in choices:
        one = c['choix'][k]
        draw.rectangle((0, y, WIDE, y + line), fill=A.BAND)
        draw.rectangle((0, y, 132, y + line), fill=A.TONE)
        draw.text((66, y + line // 2), '%d.%d' % (n, k), font=A.font(34), fill=(255, 255, 255), anchor='mm')
        f = A.font(31)
        draw.text((152, y + line // 2), one['titre'], font=f, fill=A.INK, anchor='lm')
        x = 152 + draw.textlength(one['titre'], font=f) + 24
        draw.text((x, y + line // 2), one['texte'], font=A.fitted(draw, one['texte'], WIDE - x - 18, 25, False), fill=A.SOFT, anchor='lm')
        y += line
        last = 0
        for i, x, wide, high, name, p in A.rangees(mod, k):
            if i != last:
                y, last = y + v['rangs'][last][0] + GAP, i
            path = os.path.join(shots, '%s-%d_%s.png' % (n, k, name))
            sheet.paste(Image.open(path).convert('RGB').resize((wide, high), Image.LANCZOS) if p.get('scene') else laid(path, (wide, high)), (x, y))
        y += v['rangs'][last][0] + GAP
    os.makedirs(dest, exist_ok=True)
    path = os.path.join(dest, '%s-choix.jpg' % n)
    sheet.save(path, quality=90)
    print(path, sheet.size)
    return path


def main(argv):
    choices = [int(k) for k in argv[4].split(',')] if len(argv) > 4 and argv[4][0].isdigit() else [1, 2, 3]
    scale = 1 if 'brouillon' in argv else 2
    mod = importlib.import_module(argv[1])
    models, dest = os.path.abspath(argv[2]), os.path.abspath(argv[3])
    shots = os.path.join(models, 'photos')
    os.makedirs(shots, exist_ok=True)
    photos = plan(mod, models, shots, choices, scale)
    if 'monter' not in argv:                                                                # « monter » : refaire la planche sans refaire les photos
        shoot(photos, shots)
    board(mod, shots, dest, choices)


if __name__ == '__main__':
    main(sys.argv)
