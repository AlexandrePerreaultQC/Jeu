"""Une seule image pour choisir : les treize bêtes et leurs trois propositions, vues de trois quarts.

python recapitulatif.py <dossier des photos> <sortie.jpg>
« luit » : la proposition a ses propres lumières (sa photo « nuit » existe)."""
import os
import sys

from PIL import Image, ImageDraw

from choix import BETES, CHOIX
from planches import BADGE, BAND, INK, PAPER, SOFT, fitted, font

CELL = (480, 360)
HEAD, FOOT, GAP, ACROSS = 58, 54, 14, 2  # bandeau, légende, marge, bêtes par rangée


def carte(draw, sheet, photos, number, x, y):
    """Une bête : son nom, puis ses trois propositions côte à côte."""
    name = BETES[number][0]
    draw.rectangle((x, y, x + 3 * CELL[0], y + HEAD), fill=BAND)
    draw.text((x + 18, y + HEAD // 2), '%d  %s' % (number, name[0].upper() + name[1:]), font=font(34), fill=INK, anchor='lm')
    for k in range(3):
        key, left, top = '%d.%d' % (number, k + 1), x + k * CELL[0], y + HEAD
        sheet.paste(Image.open(os.path.join(photos, key + '_face.png')).convert('RGB').resize(CELL, Image.LANCZOS), (left, top))
        if os.path.exists(os.path.join(photos, key + '_nuit.png')):
            draw.rectangle((left + CELL[0] - 70, top, left + CELL[0], top + 34), fill=PAPER)
            draw.text((left + CELL[0] - 35, top + 17), 'luit', font=font(22, False), fill=(240, 190, 96), anchor='mm')
        low = top + CELL[1]
        draw.rectangle((left, low, left + 92, low + FOOT), fill=BADGE)
        draw.text((left + 46, low + FOOT // 2), key, font=font(30), fill=(255, 255, 255), anchor='mm')
        title = CHOIX[key][0]
        draw.text((left + 104, low + FOOT // 2), title, font=fitted(draw, title, CELL[0] - 116, 27, False), fill=INK, anchor='lm')


def main(photos, out):
    size = (3 * CELL[0], HEAD + CELL[1] + FOOT)
    rows = -(-(len(BETES) + 1) // ACROSS)
    sheet = Image.new('RGB', (ACROSS * size[0] + (ACROSS - 1) * GAP, rows * size[1] + (rows - 1) * GAP), PAPER)
    draw = ImageDraw.Draw(sheet)
    draw.text((60, 130), 'Bêtes et montures', font=font(104), fill=INK, anchor='lm')
    draw.text((60, 240), '%d bêtes, 3 choix chacune' % len(BETES), font=font(52, False), fill=SOFT, anchor='lm')
    draw.text((60, 340), 'Réponds avec les numéros que tu aimes,', font=font(38, False), fill=SOFT, anchor='lm')
    draw.text((60, 392), 'plusieurs par bête si tu veux.', font=font(38, False), fill=SOFT, anchor='lm')
    for k, number in enumerate(sorted(BETES), 1):
        carte(draw, sheet, photos, number, (k % ACROSS) * (size[0] + GAP), (k // ACROSS) * (size[1] + GAP))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out, quality=88)
    print(out, sheet.size)


if __name__ == '__main__':
    main(*sys.argv[1:3])
