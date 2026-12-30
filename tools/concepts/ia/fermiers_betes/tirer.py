"""Lance photo.gd dans la copie du jeu : tirer(photos) écrit le plan, fait les photos et rend leurs chemins.

La copie se prépare avec copie.py ; la cour, les matières et le pré viennent de ../village et ../nature (COUR, IMAGES, PRE).
"""
import json
import os
import subprocess
import sys

COPY = os.environ.get('COPIE', '/tmp/w/jeu')
WAIT = 280                                                          # secondes, par lot de photos


def tirer(photos, plan='/tmp/w/fb/plan.json', by=8, quiet=True):
    """Fait les photos par lots (une partie de Godot chacun) ; refait seul un lot raté, une fois."""
    base = {'cour': os.environ['COUR'], 'images': os.environ['IMAGES'], 'pre': os.environ['PRE']}
    for k in range(0, len(photos), by):
        lot = photos[k:k + by]
        for one in lot:
            if os.path.exists(one['out']):
                os.remove(one['out'])
        json.dump({**base, 'photos': lot}, open(plan, 'w'))
        for attempt in range(2):
            run = subprocess.run(['xvfb-run', '-a', 'timeout', '-k', '3', str(WAIT), 'godot', '--audio-driver', 'Dummy', '--rendering-driver', 'opengl3', '--path', COPY,
                                  '-s', 'tools/concepts/ia/fermiers_betes/photo.gd', '--', plan], capture_output=True, text=True)
            words = [w for w in (run.stdout + run.stderr).splitlines() if 'ERROR' in w or 'error' in w.lower()]
            missing = [one['out'] for one in lot if not os.path.exists(one['out'])]
            if not missing:
                break
        if words and not quiet or missing:
            print('\n'.join(words[:20]))
        if missing:
            sys.exit('photos manquantes : ' + ', '.join(missing))
    return [one['out'] for one in photos]


def ensemble(paths, out, wide=1800, columns=3, tone=(70, 74, 76)):
    """Une feuille d'essai : les photos côte à côte, pour les regarder d'un coup."""
    from PIL import Image
    pics = [Image.open(p).convert('RGBA') for p in paths]
    w = wide // columns
    pics = [p.resize((w, round(p.height * w / p.width)), Image.LANCZOS) for p in pics]
    rows = [pics[k:k + columns] for k in range(0, len(pics), columns)]
    sheet = Image.new('RGB', (w * columns, sum(max(p.height for p in r) for r in rows)), tone)
    y = 0
    for r in rows:
        for k, p in enumerate(r):
            sheet.paste(p, (k * w, y), p)
        y += max(p.height for p in r)
    sheet.save(out, quality=92)
