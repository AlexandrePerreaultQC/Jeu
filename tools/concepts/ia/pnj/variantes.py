"""Planche de variantes d'un modèle déjà choisi, dont un seul détail change (une couronne, un casque) :
une colonne par variante, un gros plan en haut, le personnage entier dessous.

python variantes.py <copie du jeu> <dossier des modèles> <clé de VARIANTES> <dossier de sortie> [monte]

Chaque colonne montre <dossier des modèles>/<dossier>/corps.glb ; « monte » garde les photos déjà
prises. Tout ce qui change d'une planche à l'autre est dans VARIANTES."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw

from planche import FICHES, HERE, INK, LUNE, PAPER, STRIP, TAG, fitted, font

HEAD, LINE, WIDE = 104, 104, 1000      # titre, bandeau d'une colonne, côté d'une photo (px)
VARIANTES = {
    'couronne': dict(numero=13, choix=1, titre='13.1. Trois couronnes de fer noir, sans pierre', fichier='13-1-couronnes', large=660,
                     rangs=(dict(vue='pres', haut=700, options=('--point=0,1.765,-0.03', '--rayon=0.285')),
                            dict(vue='face', haut=760, nuit=True, options=('--marge=0.98',))),
                     colonnes=(dict(dossier='13-1a', nom='13.1a', titre='Les lames', mots='Droites et nettes, une longue descend sur le front.'),
                               dict(dossier='13-1b', nom='13.1b', titre='Les éclats', mots='Tordus et ébréchés, comme arrachés à la forge.'),
                               dict(dossier='13-1c', nom='13.1c', titre='L\'éventail de fer', mots='Un éventail de pointes fines, avec protège-tempes.'))),
    'tete': dict(numero=18, choix=1, titre='18.1. Le gobelin ferrailleur, sans sa passoire', fichier='18-1-tetes', large=780,
                 rangs=(dict(vue='pres', haut=720, options=('--point=0,1.60,-0.05', '--rayon=0.40')),
                        dict(vue='face', haut=800, nuit=True, options=('--marge=0.98',))),
                 colonnes=(dict(dossier='18-1a', nom='18.1a', titre='Sans casque', mots='Une houppe sale, nouée et percée d\'une fourchette.'),
                           dict(dossier='18-1b', nom='18.1b', titre='Casque changé', mots='Une calotte de cuir et une crête de couteaux.'))),
}


def photos(game, models, sheet):
    fiche = FICHES[sheet['numero']]
    choix = fiche['choix'][sheet['choix'] - 1]
    jobs = []
    for col in sheet['colonnes']:
        folder = os.path.join(models, col['dossier'])
        for r, row in enumerate(sheet['rangs']):
            options = ['--type=' + fiche['type'], '--kind=' + fiche['kind'], '--modele=' + folder, '--arme=' + fiche['arme'], '--bouclier=%d' % choix.get('bouclier', 0),
                       '--taille=%d' % WIDE, '--vues=' + row['vue'], '--out=%s/r%d' % (folder, r)] + list(row['options'])
            if row.get('nuit'):
                options += ['--nuit', '--decor=' + fiche['decor'], '--lampe=' + choix['lampes'] + ';' + LUNE]
            jobs.append((folder, 'r%d' % r, options))

    def shoot(job):
        folder, log, options = job
        out = subprocess.run(['bash', os.path.join(HERE, 'photo.sh'), game, os.path.join(folder, log + '.log')] + options, capture_output=True, text=True)
        if out.returncode or 'ERROR' in out.stdout:
            print(folder, log, out.stdout[-600:], out.stderr[-300:])
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(shoot, jobs))


def cadre(path, w, h):
    """La photo, remplie et recadrée au centre."""
    im = Image.open(path).convert('RGB')
    k = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def monte(models, sheet, dest):
    w, cols, rows = sheet['large'], sheet['colonnes'], sheet['rangs']
    board = Image.new('RGB', (w * len(cols), HEAD + LINE + sum(r['haut'] for r in rows)), PAPER)
    draw = ImageDraw.Draw(board)
    draw.text((board.width // 2, HEAD // 2), sheet['titre'], font=fitted(draw, sheet['titre'], board.width - 60, 50), fill=INK, anchor='mm')
    for k, col in enumerate(cols):
        x, y = w * k, HEAD
        draw.rectangle((x, y, x + w - 3, y + LINE), fill=STRIP)
        draw.rectangle((x, y, x + 138, y + LINE), fill=TAG)
        draw.text((x + 69, y + LINE // 2), col['nom'], font=font(34), fill=(255, 255, 255), anchor='mm')
        draw.text((x + 156, y + 34), col['titre'], font=font(32), fill=INK, anchor='lm')
        draw.text((x + 156, y + 74), col['mots'], font=fitted(draw, col['mots'], w - 176, 25, False), fill=INK, anchor='lm')
        y += LINE
        for r, row in enumerate(rows):
            board.paste(cadre(os.path.join(models, col['dossier'], 'r%d_%s.png' % (r, row['vue'])), w - 3, row['haut']), (x, y))
            y += row['haut']
    os.makedirs(dest, exist_ok=True)
    path = os.path.join(dest, sheet['fichier'] + '.jpg')
    board.save(path, quality=90)
    print(path, board.size, os.path.getsize(path) // 1024, 'Ko')


if __name__ == '__main__':
    game, models, key, dest = sys.argv[1:5]
    if 'monte' not in sys.argv[5:]:
        photos(game, models, VARIANTES[key])
    monte(models, VARIANTES[key], dest)
