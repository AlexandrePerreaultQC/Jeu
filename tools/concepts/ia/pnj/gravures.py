"""Dessins posés à plat dans la peinture : mots gravés, affiches de recherche, plaques funéraires.
Chaque dessin est une petite image en gris faite avec Pillow, lue ensuite en mètres."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

F = np.float32
POLICE = '/usr/share/fonts/truetype/dejavu/DejaVuSerif%s.ttf'


def police(size, bold=True):
    return ImageFont.truetype(POLICE % ('-Bold' if bold else ''), size)


def lire(image, width, height, center=(0.0, 0.0), soft=0.0):
    """Fonction (x, y en mètres, y vers le bas) -> valeur 0 à 1 de l'image ; 0 dehors."""
    im = image.convert('L')
    if soft:
        im = im.filter(ImageFilter.GaussianBlur(soft))
    a = np.asarray(im, F) / 255.0
    h, w = a.shape

    def value(x, y):
        u, v = ((x - center[0]) / width + 0.5) * w - 0.5, ((y - center[1]) / height + 0.5) * h - 0.5
        ok = (u > 0) & (u < w - 1) & (v > 0) & (v < h - 1)
        u, v = np.clip(u, 0, w - 1.001), np.clip(v, 0, h - 1.001)
        i, j = u.astype(int), v.astype(int)
        fu, fv = u - i, v - j
        q = (a[j, i] * (1 - fu) + a[j, i + 1] * fu) * (1 - fv) + (a[j + 1, i] * (1 - fu) + a[j + 1, i + 1] * fu) * fv
        return (q * ok).astype(F)
    return value


def lignes(rows, size=(512, 256), gap=1.12, bold=True, margin=0.06):
    """Lignes de texte centrées, chacune aussi grande que la place le permet : (texte, part de hauteur)."""
    im = Image.new('L', size, 0)
    d = ImageDraw.Draw(im)
    total = sum(p for _, p in rows)
    y = size[1] * margin
    room = size[1] * (1 - 2 * margin)
    for text, part in rows:
        high = room * part / total
        k = int(high / gap)
        while k > 6 and d.textlength(text, font=police(k, bold)) > size[0] * (1 - 2 * margin):
            k -= 1
        d.text((size[0] / 2, y + high / 2), text, font=police(k, bold), fill=255, anchor='mm')
        y += high
    return im


def affiche(portrait, prix, seed=0, titre='RECHERCHÉ'):
    """Avis de recherche à l'encre : titre, portrait gravé, prix. portrait(draw, cx, cy, r) dessine."""
    w, h = 384, 512
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    k = 60
    while d.textlength(titre, font=police(k)) > w * 0.86:
        k -= 1
    d.text((w / 2, 48), titre, font=police(k), fill=255, anchor='mm')
    d.line((36, 84, w - 36, 84), fill=255, width=4)
    portrait(d, w // 2, 236, 96)
    d.rectangle((60, 104, w - 60, 372), outline=255, width=4)
    d.text((w / 2, 408), 'MORT OU VIF', font=police(34), fill=255, anchor='mm')
    d.text((w / 2, 462), prix, font=police(46), fill=255, anchor='mm')
    rnd = np.random.default_rng(seed)
    a = np.asarray(im, F)
    wear = np.asarray(Image.fromarray((rnd.random((h // 8, w // 8)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), F) / 255   # encre mangée
    return Image.fromarray((a * np.clip(1.5 - 0.9 * wear, 0, 1)).astype(np.uint8))


def visage_encre(d, x, y, r, barbe=True, oeil=False, chapeau=None, hachures=9):
    """Tête gravée à gros traits : contour, yeux, nez, bouche, hachures d'ombre."""
    d.ellipse((x - r * 0.72, y - r, x + r * 0.72, y + r), outline=255, width=6)
    for s in (-1, 1):
        d.line((x + s * r * 0.48, y - r * 0.26, x + s * r * 0.12, y - r * 0.16), fill=255, width=9)
        if s > 0 and oeil:
            d.ellipse((x + r * 0.08, y - r * 0.18, x + r * 0.54, y + r * 0.18), fill=255)
            d.line((x - r * 0.62, y - r * 0.62, x + r * 0.68, y + r * 0.10), fill=255, width=6)
        else:
            d.ellipse((x + s * r * 0.30 - 8, y - 7, x + s * r * 0.30 + 8, y + 7), fill=255)
    d.line((x, y - r * 0.10, x - r * 0.10, y + r * 0.30, x + r * 0.06, y + r * 0.34), fill=255, width=6)
    d.line((x - r * 0.28, y + r * 0.56, x + r * 0.28, y + r * 0.52), fill=255, width=7)
    if barbe:
        rnd = random.Random(int(x + y))
        for k in range(26):
            a = math.pi * (0.12 + 0.76 * k / 25)
            q = (x + math.cos(a) * r * 0.70, y + math.sin(a) * r * 0.92)
            d.line((q[0], q[1], q[0] + math.cos(a) * r * 0.10, q[1] + r * rnd.uniform(0.18, 0.34)), fill=255, width=5)
    for k in range(hachures):
        t = -0.55 + 1.05 * k / hachures
        half = 0.72 * math.sqrt(max(1 - t * t, 0))
        d.line((x + r * half * 0.62, y + r * t, x + r * half * 0.98, y + r * (t - 0.10)), fill=255, width=3)
    if chapeau:
        chapeau(d, x, y, r)
