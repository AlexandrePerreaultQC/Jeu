"""Une planche d'ensemble pour un groupe d'éléments : une ligne par élément, ce que le jeu montre aujourd'hui puis les
trois choix, avec leurs numéros et leurs noms. Les photos sont celles de planche.py.
python groupe.py <titre> <sortie.jpg> <script eNN_nom>:<dossier des modèles> …
HAUT=330 : la hauteur d'une photo ; COLONNES=1 : une colonne par élément et un choix par ligne, pour des photos très larges."""
import importlib
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from planche import BAND, INK, PAPER, SOFT, TONE, backdrop, font, fitted, laid  # noqa: E402

WIDE, NOW, GAP = 2400, 420, 12
HEAD, LINE = 96, 46  # les bandeaux du titre et de chaque ligne
CELL = (WIDE - NOW - 3 * GAP) // 3
SEUIL = 12  # l'opacité à partir de laquelle un point compte comme l'objet


def trimmed(path, size, margin=1.12):
    """La photo entière, recadrée sur l'objet pour remplir la case ; une photo sans fond détouré remplit toute la case."""
    im = Image.open(path).convert('RGBA')
    box = im.getchannel('A').point(lambda v: 255 if v > SEUIL else 0).getbbox()
    if not box:
        return backdrop(size)
    if im.getchannel('A').getextrema()[0] > 250:
        k = min(im.size[0] / size[0], im.size[1] / size[1])
        x, y = (im.size[0] - size[0] * k) / 2, (im.size[1] - size[1] * k) / 2
        return im.crop((int(x), int(y), int(x + size[0] * k), int(y + size[1] * k))).resize(size, Image.LANCZOS).convert('RGB')
    w, h = (box[2] - box[0]) * margin, (box[3] - box[1]) * margin
    k = max(w / size[0], h / size[1])
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    if box[3] >= im.size[1] - 1:  # un buste coupé par le bas de la photo touche aussi le bas de la case
        cy = im.size[1] - size[1] * k / 2
    crop = im.crop((int(cx - size[0] * k / 2), int(cy - size[1] * k / 2), int(cx + size[0] * k / 2), int(cy + size[1] * k / 2)))
    tmp = path[:-4] + '_case.png'
    crop.resize(size, Image.LANCZOS).save(tmp)
    out = laid(tmp, size)
    os.remove(tmp)
    return out


def case(sheet, draw, mod, shots, k, x, y, large, haut):
    """Un choix : son numéro, son titre, puis ses photos (VUES['groupe'] : lesquelles, et leur part de la case ; sinon la vue entière)."""
    n, titre = mod.CHOIX['numero'], mod.CHOIX['choix'][k]['titre']
    draw.rectangle((x, y, x + large, y + LINE), fill=BAND)
    draw.rectangle((x, y, x + 84, y + LINE), fill=TONE)
    draw.text((x + 42, y + LINE // 2), '%d.%d' % (n, k), font=font(26), fill=(255, 255, 255), anchor='mm')
    draw.text((x + 98, y + LINE // 2), titre, font=fitted(draw, titre, large - 110, 26), fill=INK, anchor='lm')
    for name, wide in mod.VUES.get('groupe', [('entier', 1.0)]):
        sheet.paste(trimmed(os.path.join(shots, '%s-%d_%s.png' % (n, k, name)), (int(large * wide), haut)), (x, y + LINE))
        x += int(large * wide)


def feuille(title, haut):
    sheet = Image.new('RGB', (WIDE, haut), PAPER)
    draw = ImageDraw.Draw(sheet)
    draw.text((26, HEAD // 2), title, font=font(46), fill=INK, anchor='lm')
    return sheet, draw


def en_lignes(title, rows, tall):
    # VUES['groupe_haut'] : la hauteur d'une ligne, quand un élément demande plus ou moins de place que les autres ; 0 : comme les autres
    talls = [mod.VUES.get('groupe_haut') or tall for mod, _ in rows]
    sheet, draw = feuille(title, HEAD + sum(talls) + (LINE + GAP) * len(rows))
    y = HEAD
    for (mod, shots), tall in zip(rows, talls):
        c = mod.CHOIX
        draw.rectangle((0, y, WIDE, y + LINE), fill=BAND)
        name = '%d. %s' % (c['numero'], c['element'])
        draw.text((14, y + LINE // 2), name, font=fitted(draw, name, NOW - 24, 28), fill=INK, anchor='lm')
        now = os.path.join(shots, '%s-actuel.png' % c['numero'])
        if os.path.exists(now):
            sheet.paste(trimmed(now, (NOW, tall), 1.25), (0, y + LINE))
            draw.text((12, y + LINE + tall - 10), "aujourd'hui", font=font(20, False), fill=INK, anchor='lb', stroke_width=3, stroke_fill=PAPER)
        for q, k in enumerate(sorted(c['choix'])):
            case(sheet, draw, mod, shots, k, NOW + GAP + q * (CELL + GAP), y, CELL, tall)
        y += LINE + tall + GAP
    return sheet


def en_colonnes(title, rows, tall):
    """Une colonne par élément, un choix par ligne : pour des photos bien plus larges que hautes."""
    large = (WIDE - GAP * (len(rows) - 1)) // len(rows)
    sheet, draw = feuille(title, HEAD + 3 * (LINE + tall + GAP))
    for i, (mod, shots) in enumerate(rows):
        for q, k in enumerate(sorted(mod.CHOIX['choix'])):
            case(sheet, draw, mod, shots, k, i * (large + GAP), HEAD + q * (LINE + tall + GAP), large, tall)
    return sheet


def main(argv):
    rows = [(importlib.import_module(script), os.path.join(models, 'photos')) for script, models in (a.rsplit(':', 1) for a in argv[3:])]
    sheet = (en_colonnes if os.environ.get('COLONNES') else en_lignes)(argv[1], rows, int(os.environ.get('HAUT', 210)))
    sheet.save(argv[2], quality=90)
    print(argv[2], sheet.size)


if __name__ == '__main__':
    main(sys.argv)
