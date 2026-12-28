"""Les races choisies, dans une vraie partie : une image pour les montures, une pour dehors, une pour les grottes.

python en_jeu.py <dossier des photos> <dossier de sortie> [graine] [montures|dehors|grottes]
Photos : tools/capture_breeds_world.gd, en 1920 x 1080."""
import os
import sys

from PIL import Image, ImageDraw

from choix import CHOIX
from planches import BADGE, INK, PAPER, SOFT, fitted, font

CELL, HEAD, FOOT, GAP = (960, 540), 130, 62, 12
# planche -> (titre, [(photo, numéros, légende ou rien pour le titre du choix, part gardée [milieu, largeur], toute la largeur)])
PLANCHES = {
    'montures': ('Tes montures, dans une vraie partie', [
        ('cavaliers', '35, 36', 'Les deux poneys et les deux chevaux', (0.508, 0.57, 0.66), True),
        ('destriers', '37, 38', 'Les deux coursiers et les deux destriers', (0.508, 0.57, 0.66), True),
        ('cavaliers_nuit', '35, 36', 'La nuit : leurs lanternes éclairent le chemin', (0.508, 0.57, 0.66), True),
        ('destriers_nuit', '37, 38', 'La nuit : le feu du 38.1 reste sur lui', (0.508, 0.57, 0.66), True),
    ]),
    'dehors': ('Tes bêtes, dans une vraie partie', [
        ('loups_gris', '30.1', None, (0.50, 0.64, 0.46), False), ('loups_enchaines', '30.2', None, (0.50, 0.64, 0.46), False),
        ('ours', '31.1', None, (0.52, 0.68, 0.42), False), ('ours_runes', '31.3', None, (0.52, 0.64, 0.46), False),
        ('lapins', '26.1', None, (0.50, 0.77, 0.40), False), ('renard', '27.1', None, (0.50, 0.81, 0.30), False),
        ('cerfs', '28.1', None, (0.50, 0.58, 0.46), False), ('sangliers', '29.1', None, (0.49, 0.74, 0.38), False),
    ]),
    'grottes': ('Tes bêtes, dans les grottes', [
        ('chauves_rousses', '32.1', None, (0.50, 0.58, 0.54), False), ('chauves_vampires', '32.2', None, (0.50, 0.58, 0.54), False),
        ('chauves_veilleuses', '32.3', None, (0.50, 0.58, 0.54), False), ('araignees_roches', '33.1', None, (0.50, 0.72, 0.54), False),
        ('araignees_verre', '33.2', None, (0.50, 0.72, 0.54), False), ('mere_oeufs', '34.1', None, (0.52, 0.68, 0.56), False),
        ('mere_voilee', '34.2', None, (0.52, 0.68, 0.56), False), ('mere_champignons', '34.3', None, (0.52, 0.68, 0.56), False),
    ]),
}


def planche(photos, out, seed, key):
    title, shots = PLANCHES[key]
    wide = 2 * CELL[0] + GAP
    high = HEAD
    left = False  # la prochaine petite photo va à gauche
    places = []
    for shot in shots:
        size = (wide, round(wide * CELL[1] / CELL[0])) if shot[4] else CELL
        if shot[4] or not left:
            places.append((0, high, size))
            high += size[1] + FOOT + GAP
            left = not shot[4]
        else:
            places.append((CELL[0] + GAP, places[-1][1], size))
            left = False
    sheet = Image.new('RGB', (wide, high - GAP), PAPER)
    draw = ImageDraw.Draw(sheet)
    draw.text((36, HEAD // 2), title, font=font(64), fill=INK, anchor='lm')
    for (name, numbers, text, part, _), (x, y, size) in zip(shots, places):
        im = Image.open(os.path.join(photos, 'ile%s_%s.png' % (seed, name))).convert('RGB')
        half = part[2] / 2
        box = tuple(round(p * im.size[k % 2]) for k, p in enumerate((part[0] - half, part[1] - half, part[0] + half, part[1] + half)))
        sheet.paste(im.resize(size, Image.LANCZOS, box), (x, y))
        low = y + size[1]
        badge = max(110, round(draw.textlength(numbers, font=font(34))) + 36)
        draw.rectangle((x, low, x + badge, low + FOOT), fill=BADGE)
        draw.text((x + badge // 2, low + FOOT // 2), numbers, font=font(34), fill=(255, 255, 255), anchor='mm')
        text = text or CHOIX[numbers][0]
        draw.text((x + badge + 20, low + FOOT // 2), text, font=fitted(draw, text, size[0] - badge - 30, 32, False), fill=SOFT, anchor='lm')
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, 'betes-en-jeu-%s.jpg' % key)
    sheet.save(path, quality=88)
    print(path, sheet.size)


if __name__ == '__main__':
    for name in sys.argv[4:] or PLANCHES:
        planche(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else '1', name)
