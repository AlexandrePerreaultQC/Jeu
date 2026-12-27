"""Planches de choix d'un PNJ : une vue d'ensemble (les 9 choix de face, l'actuel en tête) et
une planche par modèle d'IA (face, gros plan, dos).

python board.py <dossier des photos> <numéro du PNJ> <nom du PNJ> <dossier de sortie>

Le dossier des photos contient actuel_<vue>.png, <modele>-<k>_<vue>.png (vues face, pres, dos,
et nuit s'il y en a une : portraits.gd --feux) et <modele>.json : {"choices": [{"k": 1, "title": "...", "pitch": "..."}]}.
Des photos en largeur (le dragon) font deux rangées de vues par choix, avec le vol et le profil ;
chaque photo garde ses proportions, à la hauteur de sa rangée.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
MODELS = (('opus', 'Opus', (196, 106, 62)), ('sonnet', 'Sonnet', (86, 128, 178)), ('fable', 'Fable', (112, 150, 96)))
INK, PAPER = (236, 232, 222), (24, 26, 30)
TALL = dict(cell=(600, 667), rows=(('face', 'pres', 'dos', 'nuit'),), current=('face', 'pres', 'dos'))          # photos en hauteur
WIDE = dict(cell=(900, 600), rows=(('face', 'vol', 'pres'), ('dos', 'nuit', 'profil')), current=('face', 'vol', 'dos'))      # photos en largeur
LABELS = dict(face='face', pres='gros plan', dos='dos', vol='en vol', profil='profil', nuit='la nuit')


def font(size, bold=True):
    return ImageFont.truetype(FONT % ('-Bold' if bold else ''), size)


def fitted(draw, text, width, size, bold=True):
    while size > 14 and draw.textlength(text, font=font(size, bold)) > width:
        size -= 1
    return font(size, bold)


def width(path, tall):
    """Largeur d'une photo ramenée à cette hauteur, sans l'écraser."""
    with Image.open(path) as shot:
        return round(tall * shot.width / shot.height)


def cell(board, path, at, number, title, color, tall):
    size = (width(path, tall), tall)
    board.paste(Image.open(path).convert('RGB').resize(size, Image.LANCZOS), at)
    draw = ImageDraw.Draw(board)
    x, y = at
    draw.rectangle((x, y, x + size[0], y + 56), fill=PAPER)
    draw.rectangle((x, y, x + 112, y + 56), fill=color)
    draw.text((x + 56, y + 28), number, font=font(30), fill=(255, 255, 255), anchor='mm')
    draw.text((x + 126, y + 28), title, font=fitted(draw, title, size[0] - 140, 26), fill=INK, anchor='lm')
    return x + size[0]


def choices(source, key):
    path = os.path.join(source, key + '.json')
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        return {int(c['k']): c for c in json.load(f)['choices']}


def main(source, number, name, dest):
    os.makedirs(dest, exist_ok=True)
    with Image.open(os.path.join(source, 'actuel_face.png')) as shot:
        plan = WIDE if shot.width > shot.height else TALL
    w, h = plan['cell']
    head = 120
    present = [(i, m) for i, m in enumerate(MODELS) if choices(source, m[0])]
    board = Image.new('RGB', (w * 3, head + h * (len(present) + 1)), PAPER)
    draw = ImageDraw.Draw(board)
    title = '%s. %s : %d propositions' % (number, name, sum(len(choices(source, m[0])) for _, m in present))
    draw.text((w * 3 // 2, head // 2), title, font=fitted(draw, title, w * 3 - 60, 52), fill=INK, anchor='mm')
    for x, view in enumerate(plan['current']):
        cell(board, os.path.join(source, 'actuel_%s.png' % view), (w * x, head), 'actuel', 'dans le jeu, ' + LABELS[view], (110, 110, 116), h)
    for row, (i, (key, model, color)) in enumerate(present):
        for k, c in sorted(choices(source, key).items()):
            n = '%s.%d' % (number, i * 3 + k)
            cell(board, os.path.join(source, '%s-%d_face.png' % (key, k)), (w * (k - 1), head + h * (row + 1)), n, '%s · %s' % (model, c['title']), color, h)
    board.save(os.path.join(dest, '%s-ensemble.jpg' % number), quality=90)
    for i, (key, model, color) in present:
        items = sorted(choices(source, key).items())
        photo = lambda k, view: os.path.join(source, '%s-%d_%s.png' % (key, k, view))
        views = [[v for v in row if all(os.path.exists(photo(k, v)) for k, _ in items)] for row in plan['rows']]
        wide = max(sum(width(photo(items[0][0], v), h) for v in row) for row in views)
        tall = h * len(views) + 64
        sheet = Image.new('RGB', (wide, head + tall * len(items)), PAPER)
        draw = ImageDraw.Draw(sheet)
        title = '%s. %s : propositions %s%s' % (number, name, "d'" if model[0] in 'AEIOUY' else 'de ', model)
        draw.text((wide // 2, head // 2), title, font=fitted(draw, title, wide - 60, 52), fill=INK, anchor='mm')
        for row, (k, c) in enumerate(items):
            n = '%s.%d' % (number, i * 3 + k)
            top = head + tall * row
            text = '%s  %s. %s' % (n, c['title'], c.get('pitch', ''))
            draw.rectangle((0, top, wide, top + 64), fill=(38, 41, 47))
            draw.text((20, top + 32), text, font=fitted(draw, text, wide - 40, 30, False), fill=INK, anchor='lm')
            for y, line in enumerate(views):
                x = 0
                for view in line:
                    x = cell(sheet, photo(k, view), (x, top + 64 + h * y), n, c['title'], color, h)
        sheet.save(os.path.join(dest, '%s-%s.jpg' % (number, key)), quality=90)
    print(sorted(os.listdir(dest)))


if __name__ == '__main__':
    main(*sys.argv[1:5])
