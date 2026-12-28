"""Planche de choix d'un habitant : une ligne par proposition (face, gros plan, dos, côté), et une vue
d'ensemble avec le modèle actuel du jeu.

python planche.py <dossier des photos> <préfixe NN-nom> <dossier des photos actuelles> <titre> <sortie> [gardés]
gardés : les choix retenus seulement, par exemple 1,3 (sans rien : les trois).
Les photos viennent de portrait_habitant.gd : <préfixe>-<k>_<vue>.png et <préfixe>-<k>.json."""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
INK, PAPER, BAND, TAG, OLD = (236, 232, 222), (24, 26, 30), (38, 41, 47), (196, 106, 62), (110, 110, 116)
VIEWS = (('face', 'face'), ('pres', 'gros plan'), ('dos', 'dos'), ('cote', 'côté'))
W, H = 560, 622


def font(size, bold=True):
    return ImageFont.truetype(FONT % ('-Bold' if bold else ''), size)


def fitted(draw, text, width, size, bold=True):
    while size > 14 and draw.textlength(text, font=font(size, bold)) > width:
        size -= 1
    return font(size, bold)


def photo(path, size=(W, H)):
    return Image.open(path).convert('RGB').resize(size, Image.LANCZOS)


def header(draw, y, width, tag, color, title, text='', tall=60):
    draw.rectangle((0, y, width, y + tall), fill=BAND)
    draw.rectangle((0, y, 118, y + tall), fill=color)
    draw.text((59, y + tall // 2), tag, font=fitted(draw, tag, 108, 32), fill=(255, 255, 255), anchor='mm')
    f = font(30)
    draw.text((136, y + tall // 2), title, font=f, fill=INK, anchor='lm')
    x = 136 + draw.textlength(title, font=f) + 22
    if text:
        draw.text((x, y + tall // 2), text, font=fitted(draw, text, width - x - 16, 25, False), fill=(196, 194, 186), anchor='lm')


def main(source, prefix, current, title, dest, kept=''):
    os.makedirs(dest, exist_ok=True)
    first = prefix.split('-')[0]
    number = str(int(first))
    choices = [int(k) for k in kept.split(',')] if kept else [1, 2, 3]
    infos = [json.load(open(os.path.join(source, '%s-%d.json' % (prefix, k)), encoding='utf-8')) for k in choices]
    said = 'trois nouveaux choix' if not kept else 'ton choix' if len(choices) == 1 else 'tes choix'
    head, tall = 96, 60
    wide = W * len(VIEWS)
    sheet = Image.new('RGB', (wide, head + (tall + H) * len(choices)), PAPER)
    draw = ImageDraw.Draw(sheet)
    line = '%s. %s : %s' % (number, title, said)
    draw.text((wide // 2, head // 2), line, font=fitted(draw, line, wide - 60, 50), fill=INK, anchor='mm')
    for row, (k, info) in enumerate(zip(choices, infos)):
        y = head + (tall + H) * row
        header(draw, y, wide, '%s.%d' % (number, k), TAG, info['titre'], info['texte'])
        for x, (view, _) in enumerate(VIEWS):
            sheet.paste(photo(os.path.join(source, '%s-%d_%s.png' % (prefix, k, view))), (W * x, y + tall))
    sheet.save(os.path.join(dest, '%s-choix.jpg' % first), quality=90)
    # vue d'ensemble : l'actuel, puis les propositions
    cells = [('actuel', OLD, 'dans le jeu', os.path.join(current, '%s-actuel_face.png' % first))]
    cells += [('%s.%d' % (number, k), TAG, info['titre'], os.path.join(source, '%s-%d_face.png' % (prefix, k))) for k, info in zip(choices, infos)]
    wide = W * len(cells)
    board = Image.new('RGB', (wide, head + tall + H), PAPER)
    draw = ImageDraw.Draw(board)
    line = '%s. %s : dans le jeu, puis %s' % (number, title, said if kept else 'les trois choix')
    draw.text((wide // 2, head // 2), line, font=fitted(draw, line, wide - 60, 50), fill=INK, anchor='mm')
    for x, (tag, color, name, path) in enumerate(cells):
        draw.rectangle((W * x, head, W * (x + 1), head + tall), fill=BAND)
        draw.rectangle((W * x, head, W * x + 118, head + tall), fill=color)
        draw.text((W * x + 59, head + tall // 2), tag, font=fitted(draw, tag, 108, 32), fill=(255, 255, 255), anchor='mm')
        draw.text((W * x + 134, head + tall // 2), name, font=fitted(draw, name, W - 146, 27), fill=INK, anchor='lm')
        board.paste(photo(path), (W * x, head + tall))
    board.save(os.path.join(dest, '%s-ensemble.jpg' % first), quality=90)
    print(sorted(os.listdir(dest)))


if __name__ == '__main__':
    main(*sys.argv[1:7])
