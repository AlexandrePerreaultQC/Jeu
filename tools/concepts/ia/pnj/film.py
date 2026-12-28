"""Un court film des PNJ proposés, montés sur les os du jeu : chacun marche en tournant sur lui-même,
s'arrête, puis donne deux coups (ou bande son arc). Ses trois choix sont côte à côte.

python film.py <copie du jeu> <dossier des modèles> <dossier de travail> <film.mp4> <numéro> [<numéro>…] [monte]
« monte » : refait seulement le montage, avec les images déjà prises."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw

from planche import FICHES, HERE, INK, PAPER, STRIP, TAG, fitted, font

CELL, NAME, LABEL, RATE = (486, 540), 56, 48, 30


def shoot(game, models, work, number):
    """Les images des trois choix d'un personnage : une tâche par choix."""
    sheet = FICHES[number]
    for k, c in enumerate(sheet['choix'], 1):
        n = '%d-%d' % (number, k)
        folder = os.path.join(work, n)
        os.makedirs(folder, exist_ok=True)
        yield ['bash', os.path.join(HERE, 'photo.sh'), game, os.path.join(folder, 'film.log'), '--type=' + sheet['type'], '--kind=' + sheet['kind'],
               '--arme=' + sheet['arme'], '--bouclier=%d' % c.get('bouclier', 0), '--modele=' + os.path.join(models, n),
               '--out=' + os.path.join(folder, 'i'), '--taille=%d' % CELL[0], '--film']


def frame(number, path):
    """Le cadre fixe : nom du personnage en haut, numéro et titre sous chaque choix."""
    w, h = CELL
    sheet = FICHES[number]
    board = Image.new('RGB', (w * 3, NAME + h + LABEL), PAPER)
    draw = ImageDraw.Draw(board)
    draw.rectangle((0, 0, board.width, NAME), fill=STRIP)
    draw.text((18, NAME // 2), '%d' % number, font=font(34), fill=(232, 150, 100), anchor='lm')
    draw.text((82, NAME // 2), sheet['nom'], font=font(34), fill=INK, anchor='lm')
    for k, c in enumerate(sheet['choix']):
        top = NAME + h
        draw.rectangle((w * k, top, w * k + 92, top + LABEL), fill=TAG)
        draw.text((w * k + 46, top + LABEL // 2), '%d.%d' % (number, k + 1), font=font(29), fill=(255, 255, 255), anchor='mm')
        draw.text((w * k + 106, top + LABEL // 2), c['titre'], font=fitted(draw, c['titre'], w - 116, 26, False), fill=INK, anchor='lm')
    board.save(path)


def join(work, number):
    """Un personnage : ses trois films posés dans le cadre."""
    still, out = (os.path.join(work, '%d%s' % (number, end)) for end in ('.png', '.mp4'))
    frame(number, still)
    order = ['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-framerate', str(RATE), '-i', still]
    for k in range(1, 4):
        order += ['-framerate', str(RATE), '-i', os.path.join(work, '%d-%d' % (number, k), 'i_%04d.jpg')]
    place = ';'.join('[%s][%d]overlay=%d:%d:shortest=1[v%d]' % ('0' if k == 0 else 'v%d' % (k - 1), k + 1, CELL[0] * k, NAME, k) for k in range(3))
    subprocess.run(order + ['-filter_complex', place + ';[v2]format=yuv420p[v]', '-map', '[v]', '-c:v', 'libx264', '-preset', 'medium', '-crf', '24', out], check=True)
    return out


def main(game, models, work, dest, numbers, only_join):
    work, dest = os.path.abspath(work), os.path.abspath(dest)
    os.makedirs(work, exist_ok=True)
    if not only_join:
        with ThreadPoolExecutor(4) as pool:
            for out in pool.map(lambda order: subprocess.run(order, capture_output=True, text=True), [o for n in numbers for o in shoot(game, models, work, n)]):
                if out.returncode or 'ERROR' in out.stdout:
                    print(out.args[3], out.stdout[-500:], out.stderr[-300:])
    listing = os.path.join(work, 'liste.txt')
    with ThreadPoolExecutor(2) as pool, open(listing, 'w') as f:
        f.writelines("file '%s'\n" % part for part in pool.map(lambda n: join(work, n), numbers))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', listing, '-c', 'copy', '-movflags', '+faststart', dest], check=True)
    print(dest, os.path.getsize(dest) // 1024, 'Ko')


if __name__ == '__main__':
    words = sys.argv[5:]
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], [int(w) for w in words if w.isdigit()], 'monte' in words)
