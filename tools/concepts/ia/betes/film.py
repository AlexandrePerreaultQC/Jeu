"""Le film des races : les plans bout à bout, le numéro et le nom de chaque bête en bas de l'image.

python film.py <dossier des images> <film.mp4>
Images : tools/film_breeds.gd ; il faut ffmpeg."""
import glob
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

from choix import CHOIX
from planches import BADGE, INK, PAPER, font

RATE = 24  # comme RATE dans film_breeds.gd
# plan -> (numéros, légende ou rien pour le titre du choix)
PLANS = {
    'galop': ('35, 36', 'Les deux poneys et les deux chevaux'), 'cerfs': ('28.1', None), 'loups': ('30.2', None),
    'ours': ('31.3', None), 'chauves': ('32.2', None), 'mere': ('34.3', None),
}
HIGH, SIDE = 34, 20  # la légende : hauteur, marge


def legende(size, numbers, text, path):
    """Une image transparente, posée telle quelle sur tout le plan."""
    im = Image.new('RGBA', size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    badge = round(draw.textlength(numbers, font=font(18))) + 24
    wide = round(draw.textlength(text, font=font(18, False))) + 28
    low = size[1] - SIDE
    draw.rectangle((SIDE, low - HIGH, SIDE + badge, low), fill=BADGE + (255,))
    draw.rectangle((SIDE + badge, low - HIGH, SIDE + badge + wide, low), fill=PAPER + (215,))
    draw.text((SIDE + badge // 2, low - HIGH // 2), numbers, font=font(18), fill=(255, 255, 255, 255), anchor='mm')
    draw.text((SIDE + badge + 14, low - HIGH // 2), text, font=font(18, False), fill=INK + (255,), anchor='lm')
    im.save(path)


def film(folder, out, plans=PLANS):
    """plans : ../pnj/film_jeu.py a les siens."""
    with tempfile.TemporaryDirectory() as work:
        entries, steps = [], []
        for k, (shot, (numbers, text)) in enumerate(plans.items()):
            first = sorted(glob.glob(os.path.join(folder, shot + '_*.jpg')))[0]
            card = os.path.join(work, shot + '.png')
            legende(Image.open(first).size, numbers, text or CHOIX[numbers][0], card)
            entries += ['-framerate', str(RATE), '-i', os.path.join(folder, shot + '_%04d.jpg'), '-i', card]
            steps.append('[%d:v][%d:v]overlay=format=auto[p%d]' % (2 * k, 2 * k + 1, k))
        joined = ''.join('[p%d]' % k for k in range(len(plans))) + 'concat=n=%d,format=yuv420p[v]' % len(plans)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *entries, '-filter_complex', ';'.join(steps + [joined]), '-map', '[v]',
                        '-c:v', 'libx264', '-preset', 'slow', '-crf', '23', '-movflags', '+faststart', out], check=True)
    print(out, os.path.getsize(out) // 1024, 'Ko')


if __name__ == '__main__':
    film(sys.argv[1], sys.argv[2])
