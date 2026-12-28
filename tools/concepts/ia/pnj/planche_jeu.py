"""Les gens choisis tels que le jeu les montre, le jour et la nuit, avec leur numéro et leur nom.

python planche_jeu.py <dossier des planches de tools/capture_folk.gd> <image.jpg>"""
import os
import re
import sys

from PIL import Image, ImageDraw

import planche

SIZE = (400, 480)                       # une vignette de capture_folk.gd, six par rangée
CELL, COLS, GAP, LABEL, TITLE = (330, 396), 3, 14, 46, 84
VARIANTS = {'18.1a': 'sans casque', '18.1b': 'crête de couteaux'}


def chosen():
    """Les numéros, dans l'ordre de la table CHOSEN de gens.py (celui de folk.gd)."""
    source = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gens.py')).read()
    return re.findall(r"^    '([\d.]+[ab]?)': \(", source[source.index('CHOSEN'):source.index('HELD')], re.M)


def name(number):
    kind, pick = re.match(r'(\d+)\.(\d)', number).groups()
    title = planche.FICHES[int(kind)]['choix'][int(pick) - 1]['titre']
    return title + (', ' + VARIANTS[number] if number in VARIANTS else '')


def sheet(folder, out):
    looks = chosen()
    views = [Image.open(os.path.join(folder, 'gens_%s.png' % v)).convert('RGB') for v in ('face', 'nuit')]
    wide, high = CELL[0] * 2 + GAP, CELL[1] + LABEL + GAP
    rows = (len(looks) + COLS - 1) // COLS
    page = Image.new('RGB', (COLS * wide + GAP, TITLE + rows * high), planche.PAPER)
    draw = ImageDraw.Draw(page)
    draw.text((GAP + 4, 20), 'Dans le jeu, le jour et la nuit', font=planche.font(38), fill=planche.INK)
    for k, number in enumerate(looks):
        x, y = GAP + k % COLS * wide, TITLE + k // COLS * high
        at = (k % 6 * SIZE[0], k // 6 * SIZE[1])
        for v, view in enumerate(views):
            tile = view.crop((at[0], at[1], at[0] + SIZE[0], at[1] + SIZE[1])).resize(CELL, Image.LANCZOS)
            page.paste(tile, (x + v * CELL[0], y))
        draw.rectangle((x, y + CELL[1], x + 2 * CELL[0] - 1, y + CELL[1] + LABEL), fill=planche.STRIP)
        draw.text((x + 12, y + CELL[1] + 10), number, font=planche.font(22), fill=planche.TAG)
        draw.text((x + 92, y + CELL[1] + 11), name(number), font=planche.font(20, False), fill=planche.INK)
    page.save(out, quality=92)
    print(out, page.size)


if __name__ == '__main__':
    sheet(sys.argv[1], sys.argv[2])
