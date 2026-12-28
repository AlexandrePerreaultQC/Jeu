"""Planches de choix d'un lieu : une par proposition, puis une vue d'ensemble avec le lieu actuel en tête.

python planche.py <numéro du lieu> <dossier des photos> <dossier de sortie>

Les photos s'appellent <préfixe>_<vue>.png (lieux.gd les prend) ; PLACES dit quelles vues montrer, dans quel ordre.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
INK, PAPER, BAND, TONE, OLD = (236, 232, 222), (24, 26, 30), (38, 41, 47), (196, 106, 62), (110, 110, 116)
CELL, SMALL = (1200, 800), (900, 600)

PLACES = {
    '39': dict(name='Village côtier', old='actuel39', wide=('haut', 'rue', 'nuit'), old_text='dans le jeu', choices=(
        dict(shots='c1', title='Les Coques renversées',
             pitch="Des pêcheurs vivent sous de vieux navires retournés : chantier naval, taverne dans un drakkar, marché sous une voile.",
             views=(('haut', "vue d'ensemble"), ('rue', 'le marché sous la voile'), ('maison', 'une maison'), ('taverne', 'la taverne-drakkar'),
                    ('chantier', 'le chantier naval'), ('mer', 'en arrivant par la mer'), ('nuit', 'la nuit, depuis le ponton'), ('nuit2', 'la nuit, au marché')),
             wide=('haut', 'maison', 'nuit2')),
        dict(shots='c2', title='Le Havre rouge',
             pitch="Un vrai port de pierre : maisons de bois peint autour d'un bassin, palans, grue, pont qui se lève, maison du port avec son fanal.",
             views=(('haut', "vue d'ensemble"), ('bassin', 'depuis une barque'), ('maison', 'les maisons du quai'), ('quai', 'sur le quai'),
                    ('pont', 'le pont-levis du port'), ('cabanes', 'les cabanes de pêche'), ('nuit', 'la nuit, dans le bassin'), ('nuit2', 'la nuit, sur le quai')),
             wide=('haut', 'maison', 'nuit')),
        dict(shots='c3', title='La Grande Baleine',
             pitch="Des maisons de tourbe entre les côtes d'une baleine géante, une taverne dans sa gueule, des boules de verre allumées la nuit.",
             views=(('haut', "vue d'ensemble"), ('nef', 'la rue sous la colonne'), ('mer', 'la gueule, depuis la plage'), ('gueule', 'la taverne sous le palais'),
                    ('maison', 'les maisons de tourbe'), ('dos', 'la queue et la grande maison'), ('nuit', 'la nuit, depuis la plage'), ('nuit2', 'la nuit, dans la rue')),
             wide=('haut', 'nef', 'nuit2')))),
    '47': dict(name='Montagne du dragon', old='actuel47', wide=('loin', 'placette', 'sommet'), old_text='dans le jeu', choices=(
        dict(shots='m1', title="L'Escalier des géants",
             pitch="Un escalier taillé pour des géants, qui gardent la porte et portent le sommet à bout de bras : feux, cascades gelées, pierres dressées.",
             views=(('haut', "vue d'ensemble"), ('nuit', "vue d'ensemble, la nuit"), ('porte', 'la porte, sous les épées des gardiens'), ('nuit2', "la placette de l'énigme, la nuit"),
                    ('gardiens', "les trois statues de l'énigme"), ('montee', 'en montant le grand escalier'), ('nuit4', 'les géants qui portent le sommet'),
                    ('dragon', 'au sommet, le Dormeur sous la colline (25.3)')),
             wide=('haut', 'porte', 'dragon2')),
        dict(shots='m2', title='Le Glacier aux ossements',
             pitch="La montagne a gelé autour d'un dragon ancêtre : son crâne ferme la porte, on monte entre ses côtes, sous son cœur de cristal.",
             views=(('profil', "vue d'ensemble"), ('profil2', "vue d'ensemble, la nuit"), ('porte', 'la porte, dans la gueule du crâne'), ('nuit4', 'la porte, la nuit'),
                    ('gardiens', "les trois statues de l'énigme"), ('coeur', 'en montant entre les côtes, la nuit'), ('aile', "l'aile de glace sur la falaise"),
                    ('dragon', 'au sommet, le Vieux Roi des glaces (25.1)')),
             wide=('profil', 'nuit4', 'dragon')),
        dict(shots='m3', title="Les Orgues de l'aurore",
             pitch="Des colonnes de basalte fendues par un cristal aux couleurs de l'aurore ; des blocs arrachés flottent autour du sommet.",
             views=(('haut', "vue d'ensemble"), ('nuit', "vue d'ensemble, la nuit"), ('porte', 'la porte de cristal'), ('nuit2', "la placette de l'énigme, la nuit"),
                    ('gardiens', "les trois statues de l'énigme"), ('nuit5', 'en montant le sentier, la nuit'), ('montee2', 'en redescendant du sommet'),
                    ('dragon', 'au sommet, le Dragon des aurores (25.2)')),
             wide=('nuit', 'porte', 'dragon')))),
}


def font(size, bold=True):
    return ImageFont.truetype(FONT % ('-Bold' if bold else ''), size)


def fitted(draw, text, width, size, bold=True):
    while size > 14 and draw.textlength(text, font=font(size, bold)) > width:
        size -= 1
    return font(size, bold)


def cell(board, path, at, size, tag, text, color):
    """Une photo, son numéro et sa légende en bandeau."""
    board.paste(Image.open(path).convert('RGB').resize(size, Image.LANCZOS), at)
    draw = ImageDraw.Draw(board)
    x, y = at
    wide = int(draw.textlength(tag, font=font(30))) + 36
    draw.rectangle((x, y, x + wide, y + 54), fill=color)
    draw.text((x + wide // 2, y + 27), tag, font=font(30), fill=(255, 255, 255), anchor='mm')
    f = fitted(draw, text, size[0] - wide - 40, 27, False)
    draw.rectangle((x + wide, y, x + wide + int(draw.textlength(text, font=f)) + 34, y + 54), fill=PAPER)
    draw.text((x + wide + 16, y + 27), text, font=f, fill=INK, anchor='lm')


def sheet(place, number, k, c, photos, out):
    w, h = CELL
    lines = (len(c['views']) + 1) // 2
    board = Image.new('RGB', (2 * w, 190 + lines * h), PAPER)
    draw = ImageDraw.Draw(board)
    title = '%s.%d  %s' % (number, k, c['title'])
    draw.text((40, 66), title, font=fitted(draw, title, 2 * w - 80, 66), fill=INK, anchor='lm')
    draw.text((40, 142), c['pitch'], font=fitted(draw, c['pitch'], 2 * w - 80, 38, False), fill=INK, anchor='lm')
    for i, (view, text) in enumerate(c['views']):
        cell(board, os.path.join(photos, '%s_%s.png' % (c['shots'], view)), (w * (i % 2), 190 + h * (i // 2)), CELL, '%s.%d' % (number, k), text, TONE)
    board.save(os.path.join(out, '%s-%d.jpg' % (number, k)), quality=88)


def main(number, photos, out):
    os.makedirs(out, exist_ok=True)
    place = PLACES[number]
    for k, c in enumerate(place['choices'], 1):
        sheet(place, number, k, c, photos, out)
    w, h = SMALL
    rows = [(place['old'], 'actuel', place['old_text'], place['wide'], OLD)]
    rows += [(c['shots'], '%s.%d' % (number, k), c['title'], c['wide'], TONE) for k, c in enumerate(place['choices'], 1)]
    board = Image.new('RGB', (3 * w, 120 + h * len(rows)), PAPER)
    draw = ImageDraw.Draw(board)
    title = '%s. %s : trois propositions' % (number, place['name'])
    draw.text((3 * w // 2, 60), title, font=fitted(draw, title, 3 * w - 60, 56), fill=INK, anchor='mm')
    for y, (shots, tag, text, views, color) in enumerate(rows):
        for x, view in enumerate(views):
            cell(board, os.path.join(photos, '%s_%s.png' % (shots, view)), (w * x, 120 + h * y), SMALL, tag, text, color)
    board.save(os.path.join(out, '%s-ensemble.jpg' % number), quality=88)
    print(sorted(os.listdir(out)))


if __name__ == '__main__':
    main(*sys.argv[1:4])
