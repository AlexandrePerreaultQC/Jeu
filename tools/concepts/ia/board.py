"""Planches de choix d'un PNJ : une vue d'ensemble (les 9 choix de face, l'actuel en tête) et
une planche par modèle d'IA (face, gros plan, dos).

python board.py <dossier des photos> <numéro du PNJ> <nom du PNJ> <dossier de sortie>

Le dossier des photos contient actuel_<vue>.png, <modele>-<k>_<vue>.png (vues face, pres, dos,
et nuit s'il y en a une : portraits.gd --feux) et <modele>.json : {"choices": [{"k": 1, "title": "...", "pitch": "..."}]}.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
MODELS = (('opus', 'Opus', (196, 106, 62)), ('sonnet', 'Sonnet', (86, 128, 178)), ('fable', 'Fable', (112, 150, 96)))
INK, PAPER = (236, 232, 222), (24, 26, 30)
CELL = (600, 667)
VIEWS = ('face', 'pres', 'dos', 'nuit')


def font(size, bold=True):
    return ImageFont.truetype(FONT % ('-Bold' if bold else ''), size)


def fitted(draw, text, width, size, bold=True):
    while size > 14 and draw.textlength(text, font=font(size, bold)) > width:
        size -= 1
    return font(size, bold)


def cell(board, path, at, number, title, color, size=CELL):
    board.paste(Image.open(path).convert('RGB').resize(size, Image.LANCZOS), at)
    draw = ImageDraw.Draw(board)
    x, y = at
    draw.rectangle((x, y, x + size[0], y + 56), fill=PAPER)
    draw.rectangle((x, y, x + 112, y + 56), fill=color)
    draw.text((x + 56, y + 28), number, font=font(30), fill=(255, 255, 255), anchor='mm')
    draw.text((x + 126, y + 28), title, font=fitted(draw, title, size[0] - 140, 26), fill=INK, anchor='lm')


def choices(source, key):
    path = os.path.join(source, key + '.json')
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        return {int(c['k']): c for c in json.load(f)['choices']}


def main(source, number, name, dest):
    os.makedirs(dest, exist_ok=True)
    w, h = CELL
    head = 120
    present = [(i, m) for i, m in enumerate(MODELS) if choices(source, m[0])]
    board = Image.new('RGB', (w * 3, head + h * (len(present) + 1)), PAPER)
    draw = ImageDraw.Draw(board)
    title = '%s. %s : %d propositions' % (number, name, sum(len(choices(source, m[0])) for _, m in present))
    draw.text((w * 3 // 2, head // 2), title, font=fitted(draw, title, w * 3 - 60, 52), fill=INK, anchor='mm')
    for x, view, label in ((0, 'face', 'face'), (1, 'pres', 'gros plan'), (2, 'dos', 'dos')):
        cell(board, os.path.join(source, 'actuel_%s.png' % view), (w * x, head), 'actuel', 'dans le jeu, ' + label, (110, 110, 116))
    for row, (i, (key, model, color)) in enumerate(present):
        for k, c in sorted(choices(source, key).items()):
            n = '%s.%d' % (number, i * 3 + k)
            cell(board, os.path.join(source, '%s-%d_face.png' % (key, k)), (w * (k - 1), head + h * (row + 1)), n, '%s · %s' % (model, c['title']), color)
    board.save(os.path.join(dest, '%s-ensemble.jpg' % number), quality=90)
    for i, (key, model, color) in present:
        items = sorted(choices(source, key).items())
        photo = lambda k, view: os.path.join(source, '%s-%d_%s.png' % (key, k, view))
        views = [v for v in VIEWS if all(os.path.exists(photo(k, v)) for k, _ in items)]
        wide = w * len(views)
        sheet = Image.new('RGB', (wide, head + (h + 64) * len(items)), PAPER)
        draw = ImageDraw.Draw(sheet)
        title = '%s. %s : propositions %s%s' % (number, name, "d'" if model[0] in 'AEIOUY' else 'de ', model)
        draw.text((wide // 2, head // 2), title, font=fitted(draw, title, wide - 60, 52), fill=INK, anchor='mm')
        for row, (k, c) in enumerate(items):
            n = '%s.%d' % (number, i * 3 + k)
            top = head + (h + 64) * row
            text = '%s  %s. %s' % (n, c['title'], c.get('pitch', ''))
            draw.rectangle((0, top, wide, top + 64), fill=(38, 41, 47))
            draw.text((20, top + 32), text, font=fitted(draw, text, wide - 40, 30, False), fill=INK, anchor='lm')
            for x, view in enumerate(views):
                cell(sheet, photo(k, view), (w * x, top + 64), n, c['title'], color)
        sheet.save(os.path.join(dest, '%s-%s.jpg' % (number, key)), quality=90)
    print(sorted(os.listdir(dest)))


if __name__ == '__main__':
    main(*sys.argv[1:5])
