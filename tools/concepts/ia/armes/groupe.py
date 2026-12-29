"""Une planche d'ensemble pour un groupe d'éléments : une ligne par élément, ce que le jeu montre aujourd'hui puis les
trois choix, avec leurs numéros et leurs noms. Les photos sont celles de planche.py.
python groupe.py <titre> <sortie.jpg> <script eNN_nom>:<dossier des modèles> …"""
import importlib
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from planche import BAND, INK, PAPER, SOFT, TONE, backdrop, font, fitted, laid  # noqa: E402

WIDE, NOW, GAP = 2400, 420, 12
CELL = (WIDE - NOW - 3 * GAP) // 3


def trimmed(path, size, margin=1.12):
    """La photo entière, recadrée sur l'objet pour remplir la case."""
    im = Image.open(path).convert('RGBA')
    box = im.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox()
    if not box:
        return backdrop(size)
    w, h = (box[2] - box[0]) * margin, (box[3] - box[1]) * margin
    k = max(w / size[0], h / size[1])
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    crop = im.crop((int(cx - size[0] * k / 2), int(cy - size[1] * k / 2), int(cx + size[0] * k / 2), int(cy + size[1] * k / 2)))
    tmp = path[:-4] + '_case.png'
    crop.resize(size, Image.LANCZOS).save(tmp)
    out = laid(tmp, size)
    os.remove(tmp)
    return out


def main(argv):
    title, dest, rows = argv[1], argv[2], [a.rsplit(':', 1) for a in argv[3:]]
    tall = int(os.environ.get('HAUT', 210))
    head, line = 96, 46
    sheet = Image.new('RGB', (WIDE, head + (tall + line + GAP) * len(rows)), PAPER)
    draw = ImageDraw.Draw(sheet)
    draw.text((26, head // 2), title, font=font(46), fill=INK, anchor='lm')
    y = head
    for script, models in rows:
        mod = importlib.import_module(script)
        c = mod.CHOIX
        n = c['numero']
        shots = os.path.join(models, 'photos')
        draw.rectangle((0, y, WIDE, y + line), fill=BAND)
        name = '%d. %s' % (n, c['element'])
        draw.text((14, y + line // 2), name, font=fitted(draw, name, NOW - 24, 28), fill=INK, anchor='lm')
        now = os.path.join(shots, '%s-actuel.png' % n)
        if os.path.exists(now):
            sheet.paste(trimmed(now, (NOW, tall), 1.25), (0, y + line))
            draw.text((12, y + line + tall - 10), "aujourd'hui", font=font(20, False), fill=SOFT, anchor='lb')
        for q, k in enumerate(sorted(c['choix'])):
            x = NOW + GAP + q * (CELL + GAP)
            draw.rectangle((x, y, x + 84, y + line), fill=TONE)
            draw.text((x + 42, y + line // 2), '%d.%d' % (n, k), font=font(26), fill=(255, 255, 255), anchor='mm')
            draw.text((x + 98, y + line // 2), c['choix'][k]['titre'], font=fitted(draw, c['choix'][k]['titre'], CELL - 110, 26), fill=INK, anchor='lm')
            # VUES['groupe'] : les photos à mettre côte à côte et leur part de la case ; sinon la vue entière
            for name, wide in mod.VUES.get('groupe', [('entier', 1.0)]):
                sheet.paste(trimmed(os.path.join(shots, '%s-%d_%s.png' % (n, k, name)), (int(CELL * wide), tall)), (x, y + line))
                x += int(CELL * wide)
        y += line + tall + GAP
    sheet.save(dest, quality=90)
    print(dest, sheet.size)


if __name__ == '__main__':
    main(sys.argv)
