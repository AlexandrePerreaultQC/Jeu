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


def baleine(size=(720, 840)):
    """Scène gravée sur une dent (scrimshaw) : le cachalot sort des vagues et brise la chaloupe.
    Encre blanche sur fond noir."""
    w, h = size
    im = Image.new('L', size, 0)
    d = ImageDraw.Draw(im)
    rnd = random.Random(6)
    P = lambda x, y: (w * x, h * y)
    line = lambda pts, k=5: d.line([P(*q) for q in pts], fill=255, width=k, joint='curve')
    # lune et étoiles
    d.ellipse([*P(0.655, 0.085), *P(0.795, 0.205)], fill=255)
    d.ellipse([*P(0.625, 0.070), *P(0.755, 0.182)], fill=0)
    for x, y, r in ((0.40, 0.095, 9), (0.53, 0.155, 6), (0.28, 0.165, 7), (0.86, 0.27, 6), (0.55, 0.065, 5)):
        X, Y = P(x, y)
        d.line([(X - r, Y), (X + r, Y)], fill=255, width=3)
        d.line([(X, Y - r * 1.4), (X, Y + r * 1.4)], fill=255, width=3)
    # le cachalot : tête carrée dressée hors de l'eau, à gauche
    top = [(0.235, 0.775), (0.205, 0.66), (0.200, 0.54), (0.215, 0.42), (0.255, 0.325), (0.330, 0.268), (0.415, 0.262), (0.470, 0.300), (0.480, 0.360)]
    front = [(0.476, 0.420), (0.470, 0.470), (0.480, 0.520), (0.520, 0.600), (0.560, 0.690), (0.600, 0.775)]
    body = [P(*q) for q in top + front]
    d.polygon(body, fill=255)
    # hachures du dos
    for k in range(26):
        t = k / 25
        x0, y0 = 0.205 + 0.03 * math.sin(t * 3.0) , 0.745 - 0.43 * t
        ln = 0.105 * (1 - 0.35 * t)
        d.line([P(x0 + 0.020, y0), P(x0 + ln * 0.6, y0 - 0.012), P(x0 + ln, y0 - 0.036)], fill=0, width=5)
    # mâchoire ouverte et ses dents
    jaw = [(0.468, 0.470), (0.530, 0.452), (0.600, 0.428), (0.655, 0.408), (0.672, 0.420), (0.640, 0.452), (0.575, 0.492), (0.500, 0.545)]
    d.polygon([P(*q) for q in jaw], fill=255)
    d.line([P(*q) for q in jaw[:4]], fill=0, width=5)
    for k in range(7):
        t = (k + 0.5) / 7
        x, y = 0.492 + 0.150 * t, 0.462 - 0.050 * t
        d.polygon([P(x - 0.009, y), P(x + 0.009, y - 0.003), P(x - 0.004, y - 0.036)], fill=255)
    # œil et sillons
    d.ellipse([*P(0.366, 0.456), *P(0.410, 0.494)], fill=0)
    d.ellipse([*P(0.380, 0.468), *P(0.400, 0.486)], fill=255)
    d.line([P(0.340, 0.446), P(0.385, 0.434), P(0.430, 0.448)], fill=0, width=5)
    for k in range(5):
        d.line([P(0.300 + 0.022 * k, 0.315 + 0.010 * k), P(0.330 + 0.022 * k, 0.360 + 0.012 * k)], fill=0, width=5)
    # souffle
    for a in (-0.6, -0.3, 0.0, 0.3, 0.6):
        line([(0.345, 0.262), (0.345 + 0.05 * a, 0.205), (0.345 + 0.17 * a, 0.180 + 0.05 * abs(a))], 4)
    # nageoire caudale, à droite derrière les vagues
    tail = [(0.800, 0.770), (0.800, 0.690), (0.785, 0.640), (0.700, 0.605), (0.665, 0.560), (0.740, 0.560), (0.812, 0.600), (0.880, 0.545), (0.950, 0.535), (0.925, 0.590), (0.850, 0.645), (0.842, 0.700), (0.850, 0.770)]
    d.polygon([P(*q) for q in tail], fill=255)
    # chaloupe cassée en deux au-dessus de la gueule
    for pts in ([(0.560, 0.330), (0.640, 0.262), (0.700, 0.292), (0.650, 0.352), (0.600, 0.372)], [(0.745, 0.300), (0.800, 0.330), (0.880, 0.402), (0.840, 0.425), (0.765, 0.392), (0.725, 0.345)]):
        d.polygon([P(*q) for q in pts], fill=255)
    for a, b in (((0.560, 0.345), (0.520, 0.215)), ((0.720, 0.250), (0.835, 0.225)), ((0.880, 0.440), (0.945, 0.350))):   # avirons
        line([a, b], 6)
        X, Y = P(*b)
        d.ellipse([X - 11, Y - 16, X + 11, Y + 16], fill=255)
    for x, y, s in ((0.612, 0.228, 1), (0.835, 0.292, -1), (0.735, 0.452, 1)):   # marins jetés à l'eau
        X, Y = P(x, y)
        d.ellipse([X - 11, Y - 34, X + 11, Y - 12], fill=255)
        d.line([(X, Y - 12), (X + 5 * s, Y + 22)], fill=255, width=11)
        d.line([(X, Y - 6), (X + 26 * s, Y - 30)], fill=255, width=6)
        d.line([(X, Y - 6), (X - 24 * s, Y - 22)], fill=255, width=6)
        d.line([(X + 5 * s, Y + 20), (X + 18 * s, Y + 44)], fill=255, width=7)
        d.line([(X + 5 * s, Y + 20), (X - 8 * s, Y + 44)], fill=255, width=7)
    # vagues : crêtes enroulées, de plus en plus serrées vers le bas
    for r, y in enumerate((0.730, 0.775, 0.822, 0.868, 0.912, 0.952)):
        n = 5 + r
        off = 0.5 * (r % 2)
        pts = []
        for k in range(n * 14 + 1):
            t = k / (n * 14)
            a = (t * n + off) * math.tau
            pts.append((t, y + 0.017 * math.sin(a) + 0.007 * math.sin(2 * a + 0.8)))
        poly = [P(*q) for q in pts] + [P(1, y + 0.05), P(0, y + 0.05)]
        d.polygon(poly, fill=0)
        d.line([P(*q) for q in pts], fill=255, width=7, joint='curve')
        for k in range(n):
            c = (k + 0.25 - off) / n
            if 0.02 < c < 0.98:
                X, Y = P(c, y + 0.024)
                d.arc([X - 26, Y - 12, X + 26, Y + 22], 190, 350, fill=255, width=4)
    return im
