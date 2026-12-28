"""Planche des têtes : chaque monture de profil et de trois quarts, avec son numéro.

python planche_tetes.py <profils.png> <trois quarts.png> <sortie.jpg> <titre>
Les deux images rangent les montures par quatre, dans l'ordre de MONTURES."""
import sys

from PIL import Image, ImageDraw

from choix import CHOIX
from planches import BADGE, INK, PAPER, SOFT, fitted, font

MONTURES = ['35.1', '35.2', '36.1', '36.2', '37.1', '37.3', '38.1', '38.3']
PER, SIDE, HEAD, FOOT, GAP = 4, 640, 120, 58, 10
PART = (0.02, 0.10, 0.80, 0.88)  # la tête, dans chaque photo (gauche, haut, droite, bas)


def tete(sheet, rank):
    x, y = rank % PER * SIDE, rank // PER * SIDE
    return sheet.crop([round(o + p * SIDE) for o, p in zip((x, y, x, y), PART)])


def main(sides, quarters, out, title):
    photos = [Image.open(path).convert('RGB') for path in (sides, quarters)]
    cell = tete(photos[0], 0).size
    wide, high = 4 * cell[0] + 3 * GAP, cell[1] + FOOT + GAP
    sheet = Image.new('RGB', (wide, HEAD + 4 * high - GAP), PAPER)
    draw = ImageDraw.Draw(sheet)
    draw.text((32, HEAD // 2), title, font=font(56), fill=INK, anchor='lm')
    for rank, number in enumerate(MONTURES):
        x, y = rank % 2 * 2 * (cell[0] + GAP), HEAD + rank // 2 * high
        for k, photo in enumerate(photos):
            sheet.paste(tete(photo, rank), (x + k * (cell[0] + GAP), y))
        low = y + cell[1]
        draw.rectangle((x, low, x + 120, low + FOOT), fill=BADGE)
        draw.text((x + 60, low + FOOT // 2), number, font=font(34), fill=(255, 255, 255), anchor='mm')
        text = CHOIX[number][0]
        draw.text((x + 140, low + FOOT // 2), text, font=fitted(draw, text, 2 * cell[0] - 160, 32, False), fill=SOFT, anchor='lm')
    sheet.save(out, quality=88)
    print(out, sheet.size)


if __name__ == '__main__':
    main(*sys.argv[1:5])
