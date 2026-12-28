"""Planche de choix d'une bête : le modèle actuel en tête, puis une rangée par proposition (trois
quarts, gros plan, dos, course, et dans le noir si elle a des lueurs).

python planches.py <dossier des photos> <photos des modèles actuels> <numéro> <sortie.jpg>
Photos attendues : <numéro>.<k>_<vue>.png ; actuelles : <type>_<vue>.png.
Avec « tetes » à la place du numéro : les têtes de cheval de choix.TETES."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

from choix import BETES, CHOIX, TETES

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
INK, SOFT, PAPER, BAND, BADGE = (236, 232, 222), (176, 174, 166), (24, 26, 30), (38, 41, 47), (196, 106, 62)
HIGH, HEAD, LINE, GAP = 600, 240, 84, 6
VIEWS = (('face', None), ('tete', 'gros plan'), ('dos', 'dos'), ('course', 'en pleine course'), ('nuit', 'dans le noir'), ('attaque', "à l'attaque"))
MOUNTS = range(35, 39)  # les montures ne mordent pas : la même pose montre la tête qui se baisse
HEADS = (('trot', 'au trot, de côté'), ('profil', 'de profil'), ('tete', 'trois quarts'), ('front', 'de face'))
KEEP = 5  # images par rangée : la dernière est « dans le noir » pour ce qui luit, sinon l'attaque


def font(size, bold=True):
    return ImageFont.truetype(FONT % ('-Bold' if bold else ''), size)


def fitted(draw, text, width, size, bold=True):
    while size > 14 and draw.textlength(text, font=font(size, bold)) > width:
        size -= 1
    return font(size, bold)


def shot(path, high=HIGH):
    im = Image.open(path).convert('RGB')
    return im.resize((round(im.width * high / im.height), high), Image.LANCZOS)


def label(draw, x, y, text):
    f = font(20, False)
    w = draw.textlength(text, font=f) + 24
    draw.rectangle((x, y - 34, x + w, y), fill=PAPER)
    draw.text((x + 12, y - 17), text, font=f, fill=SOFT, anchor='lm')


def rangees(photos, choices, views):
    """[(titre, phrase, clé, [(photo, légende)])] ; une vue sans photo est sautée, un choix sans vue aussi."""
    rows = []
    for key in sorted(choices):
        files = [(os.path.join(photos, '%s_%s.png' % (key, view)), text) for view, text in views]
        shots = [(shot(file), text) for file, text in files if os.path.exists(file)][:KEEP]
        if shots:
            rows.append((*choices[key], key, shots))
    return rows


def composer(badge, title, note, old, rows, out):
    """Bandeau (numéro, titre, modèle actuel) puis une rangée par choix."""
    wide = max(sum(im.width for im, _ in shots) + GAP * (len(shots) - 1) for *_, shots in rows)
    sheet = Image.new('RGB', (wide, HEAD + len(rows) * (HIGH + LINE + GAP)), PAPER)
    draw = ImageDraw.Draw(sheet)
    x = wide - 6
    for im in [shot(file, HEAD - 12) for file in old if os.path.exists(file)][::-1]:
        x -= im.width
        sheet.paste(im, (x, 6))
        x -= 6
    draw.text((x - 14, HEAD // 2), 'dans le jeu\naujourd\'hui', font=font(24, False), fill=SOFT, anchor='rm', align='right')
    draw.rectangle((0, 0, 170, HEAD), fill=BADGE)
    draw.text((85, HEAD // 2), badge, font=font(84), fill=(255, 255, 255), anchor='mm')
    draw.text((206, HEAD // 2 - 28), title, font=fitted(draw, title, x - 500, 72), fill=INK, anchor='lm')
    draw.text((206, HEAD // 2 + 48), note, font=font(32, False), fill=SOFT, anchor='lm')
    y = HEAD
    for title, pitch, key, shots in rows:
        draw.rectangle((0, y, wide, y + LINE), fill=BAND)
        draw.rectangle((0, y, 170, y + LINE), fill=BADGE)
        draw.text((85, y + LINE // 2), key, font=font(46), fill=(255, 255, 255), anchor='mm')
        f = font(40)
        draw.text((206, y + LINE // 2), title, font=f, fill=INK, anchor='lm')
        at = 206 + draw.textlength(title, font=f) + 40
        draw.text((at, y + LINE // 2 + 2), pitch, font=fitted(draw, pitch, wide - at - 30, 30, False), fill=SOFT, anchor='lm')
        y += LINE
        x = 0
        for im, text in shots:
            sheet.paste(im, (x, y))
            if text:
                label(draw, x, y + HIGH, text)
            x += im.width + GAP
        y += HIGH + GAP
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sheet.save(out, quality=88)
    print(out, sheet.size)


def main(photos, current, number, out):
    now = lambda kind, *views: [os.path.join(current, '%s_%s.png' % (kind, v)) for v in views]
    if number == 'tetes':
        rows = rangees(photos, TETES, HEADS)
        return composer('36', 'La tête des chevaux', '%d nouveaux choix, tous sur le même corps' % len(rows), now('horse', 'trot', 'profil', 'front'), rows, out)
    number = int(number)
    name, kind, _, _ = BETES[number]
    views = [(v, 'la tête baissée' if v == 'attaque' and number in MOUNTS else text) for v, text in VIEWS]
    rows = rangees(photos, {k: c for k, c in CHOIX.items() if k.startswith('%d.' % number)}, views)
    composer(str(number), name[0].upper() + name[1:], '%d nouveaux choix' % len(rows), now(kind, 'face', 'cote'), rows, out)


if __name__ == '__main__':
    main(*sys.argv[1:5])
