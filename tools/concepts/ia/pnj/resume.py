"""Tous les choix d'un groupe de PNJ sur une seule image : deux personnages par rangée, trois modèles
chacun, avec leurs numéros. Se sert des photos de face déjà prises par planche.py.

python resume.py <dossier des modèles> <image de sortie> <premier numéro> <dernier numéro> <titre>"""
import os
import sys

from PIL import Image, ImageDraw

from planche import FICHES, INK, PAPER, STRIP, TAG, fitted, font

CELL, NAME, LABEL, GAP, HEAD = (480, 533), 54, 50, 12, 150
PALE = (170, 168, 160)


def bloc(board, draw, models, number, x, y):
    """Un personnage : son nom, puis ses trois modèles et leurs titres."""
    w, h = CELL
    sheet = FICHES[number]
    draw.rectangle((x, y, x + w * 3, y + NAME), fill=STRIP)
    draw.text((x + 18, y + NAME // 2), '%d' % number, font=font(32), fill=(232, 150, 100), anchor='lm')
    draw.text((x + 76, y + NAME // 2), sheet['nom'], font=font(32), fill=INK, anchor='lm')
    for k, c in enumerate(sheet['choix']):
        n, left, top = '%d.%d' % (number, k + 1), x + w * k, y + NAME
        photo = Image.open(os.path.join(models, '%d-%d' % (number, k + 1), 'v_face.png')).convert('RGB')
        board.paste(photo.resize((w, h), Image.LANCZOS), (left, top))
        draw.rectangle((left, top + h, left + w, top + h + LABEL), fill=PAPER)
        draw.rectangle((left, top + h, left + 92, top + h + LABEL), fill=TAG)
        draw.text((left + 46, top + h + LABEL // 2), n, font=font(29), fill=(255, 255, 255), anchor='mm')
        draw.text((left + 106, top + h + LABEL // 2), c['titre'], font=fitted(draw, c['titre'], w - 116, 26, False), fill=INK, anchor='lm')


def main(models, dest, first, last, title):
    w, h = CELL
    numbers = list(range(first, last + 1))
    rows = (len(numbers) + 1) // 2
    high = NAME + h + LABEL + GAP
    board = Image.new('RGB', (w * 6 + GAP, HEAD + high * rows - GAP), PAPER)
    draw = ImageDraw.Draw(board)
    draw.text((28, HEAD // 2 - 24), title, font=font(56), fill=INK, anchor='lm')
    draw.text((30, HEAD // 2 + 36), '%d personnages, 3 choix chacun. Réponds avec les numéros que tu aimes, plusieurs par personnage si tu veux.' % len(numbers), font=font(28, False), fill=PALE, anchor='lm')
    for i, number in enumerate(numbers):
        bloc(board, draw, models, number, (w * 3 + GAP) * (i % 2), HEAD + high * (i // 2))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    board.save(dest, quality=88)
    print(dest, board.size, os.path.getsize(dest) // 1024, 'Ko')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
