"""Photographie les trois choix d'un élément (photo_divers.gd), puis monte sa planche, comme ../village/planche.py.
python planche_divers.py <script eNNN_nom> <dossier des modèles> <dossier des planches> [choix,…] [brouillon|monter] [seulement=r0_1,…]
VUES, en plus : 'avant': (hauteur, [photo…]) : ce que le jeu montre aujourd'hui, en grand, au-dessus des choix ; dans une photo,
« {k} » devient le numéro du choix, « {modele} » le chemin de son modèle."""
import importlib
import importlib.util
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
_spec = importlib.util.spec_from_file_location('planche_village', os.path.join(HERE, '../village/planche.py'))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)
A = P.A
from PIL import Image, ImageDraw  # noqa: E402

WIDE, GAP = A.WIDE, A.GAP
PHOTO = 'tools/concepts/ia/divers/photo_divers.gd'


def _mis(x, k, modele):
    """Le numéro du choix et le chemin de son modèle, partout où la vue les demande."""
    if isinstance(x, str):
        return x.replace('{k}', str(k)).replace('{modele}', modele)
    if isinstance(x, dict):
        return {a: _mis(b, k, modele) for a, b in x.items()}
    if isinstance(x, (list, tuple)):
        return [_mis(b, k, modele) for b in x]
    return x


def _avant(v):
    tall, row = v['avant']
    total = sum(p.get('large', 1.0) for p in row)
    room, x, out = WIDE - GAP * (len(row) - 1), 0, []
    for j, p in enumerate(row):
        wide = int(round(room * p.get('large', 1.0) / total)) if j < len(row) - 1 else WIDE - x
        out.append((x, wide, tall, 'avant%d' % j, p))
        x += wide + GAP
    return out


def plan(mod, models, shots, choices, scale):
    n, out = mod.CHOIX['numero'], []
    for k in choices:
        modele = os.path.join(models, '%s-%d.json' % (n, k))
        for _, _, wide, tall, name, p in A.rangees(mod, k):
            base = {} if 'decor' in p or 'chute' in p or p.get('vide') else {'modele': modele}
            out.append({**base, **{q: _mis(v, k, modele) for q, v in p.items() if q not in ('large', 'vide', 'mot')}, 'out': os.path.join(shots, '%s-%d_%s.png' % (n, k, name)), 'size': [int(wide * scale), int(tall * scale)]})
    if 'avant' in mod.VUES:
        for _, wide, tall, name, p in _avant(mod.VUES):
            out.append({**{q: v for q, v in p.items() if q not in ('large', 'vide', 'mot')}, 'out': os.path.join(shots, '%s_%s.png' % (n, name)), 'size': [int(wide * scale), int(tall * scale)]})
    return out


def shoot(photos, where, parts=3, temps=280):
    """Les photos se partagent entre quelques parties de Godot ; les plus lourdes d'abord, chacune la sienne."""
    parts = max(1, min(parts, (len(photos) + 1) // 2))
    runs = []
    for q in range(parts):
        mine = photos[q::parts]
        path = os.path.join(where, 'plan%d.json' % q)
        json.dump({'cour': P.COUR, 'images': P.IMAGES, 'photos': mine, **({'pre': P.PRE} if os.path.exists(P.PRE + '/pre.json') else {})}, open(path, 'w'))
        for p in mine:
            if os.path.exists(p['out']):
                os.remove(p['out'])
        runs.append(subprocess.Popen(['xvfb-run', '-a', 'timeout', '-k', '3', str(temps), 'godot', '--audio-driver', 'Dummy', '--rendering-driver', 'opengl3', '--path', A.GAME,
                                      '-s', PHOTO, '--', path], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    for run in runs:
        said = run.communicate()[0]
        bad = [l for l in said.splitlines() if ('ERROR' in l or 'at:' in l or 'Parse' in l) and 'vsync' not in l.lower() and 'V-Sync' not in l]
        if bad:
            print('\n'.join(dict.fromkeys(bad[:14])))
    missing = [p['out'] for p in photos if not os.path.exists(p['out'])]
    if missing:
        print('manque :', missing)


def _pose(sheet, draw, path, x, y, wide, high, p):
    im = Image.open(path).convert('RGB').resize((wide, high), Image.LANCZOS) if p.get('scene') or p.get('chute') else P.laid(path, (wide, high))
    sheet.paste(im, (x, y))
    if p.get('mot'):                                                                         # une légende courte, au pied de l'image
        f = A.font(21, False)
        w = draw.textlength(p['mot'], font=f)
        draw.rectangle((x, y + high - 34, x + w + 24, y + high), fill=A.PAPER)
        draw.text((x + 12, y + high - 17), p['mot'], font=f, fill=A.SOFT, anchor='lm')


def board(mod, shots, dest, choices):
    v, c = mod.VUES, mod.CHOIX
    n = c['numero']
    head, line = 104, 62
    before = v['avant'][0] + GAP if 'avant' in v else 0
    rows = {k: line + sum(h + GAP for h, _ in {**v, **c['choix'][k].get('vues', {})}['rangs']) for k in choices}
    sheet = Image.new('RGB', (WIDE, head + before + sum(rows.values())), A.PAPER)
    draw = ImageDraw.Draw(sheet)
    title = '%d. %s : trois choix' % (n, c['element'])
    draw.text((28, head // 2), title, font=A.fitted(draw, title, 1400, 50), fill=A.INK, anchor='lm')
    if before:
        draw.text((WIDE - 24, head // 2 + 14), "en dessous : dans le jeu aujourd'hui", font=A.font(24, False), fill=A.SOFT, anchor='rm')
        for x, wide, tall, name, p in _avant(v):
            _pose(sheet, draw, os.path.join(shots, '%s_%s.png' % (n, name)), x, head, wide, tall, p)
    y = head + before
    for k in choices:
        one = c['choix'][k]
        rangs = {**v, **one.get('vues', {})}['rangs']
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
                y, last = y + rangs[last][0] + GAP, i
            _pose(sheet, draw, os.path.join(shots, '%s-%d_%s.png' % (n, k, name)), x, y, wide, high, p)
        y += rangs[last][0] + GAP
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
    only = next((a[11:].split(',') for a in argv if a.startswith('seulement=')), None)
    if only:                                                                                 # quelques photos, sans monter la planche
        photos = [p for p in photos if any(p['out'].endswith('_%s.png' % o) for o in only)]
    if 'monter' not in argv:
        shoot(photos, shots)
    if only:
        print('\n'.join(p['out'] for p in photos))
    else:
        board(mod, shots, dest, choices)


if __name__ == '__main__':
    main(sys.argv)
