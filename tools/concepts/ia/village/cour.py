"""Le décor des photos : l'herbe et les cailloux d'un coin de cour (cour.glb) et un lointain de brume (horizon.png, nuit.png, soir.png).
python cour.py <dossier>"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

from atelier import IMAGES, Objet, block, boulder, mix, tints, tufts  # noqa: E402
import matieres_village as V  # noqa: E402

RAYON, CLAIR = 1.9, 0.75                                                                    # la terre battue du milieu (m), et la bande où l'herbe la gagne


def lisiere(x, z):
    """Où l'herbe commence : 0 sur la terre battue, 1 dans l'herbe (photo.gd peint le sol avec la même formule)."""
    a = np.arctan2(z, x)
    r = np.hypot(x * 0.80, z) + 0.30 * np.sin(a * 3 + 1.3) + 0.16 * np.sin(a * 7 + 0.4) + 0.08 * np.sin(x * 5.1 + z * 3.3)
    return np.clip((r - RAYON) / CLAIR, 0, 1)


def herbes():
    e = Objet('cour', 5)
    rng = np.random.default_rng(12)
    p = rng.uniform(-9, 9, (9000, 2))
    k = lisiere(p[:, 0], p[:, 1])
    far = np.hypot(*p.T)
    keep = (rng.random(len(p)) < k ** 1.5 * np.clip(1.25 - far / 9, 0.15, 1) * 0.75) & (p[:, 1] < 4.6)
    p, far = p[keep], far[keep]
    b = e.partie('herbes')
    at = np.stack([p[:, 0], 0 * far, p[:, 1]], 1)
    for lo, hi, size, wide in ((0, 0.5, (0.07, 0.15), (1.1, 1.8)), (0.5, 0.9, (0.12, 0.26), (0.9, 1.5)), (0.9, 1.01, (0.22, 0.42), (0.7, 1.1))):
        q = lisiere(at[:, 0], at[:, 2])
        here = (q >= lo) & (q < hi)
        tufts(b, at[here], size, rng, tint=(0.56, 0.64, 0.50), wide=wide)
    c = e.partie('cailloux')
    for _ in range(150):
        x, z = rng.uniform(-3.6, 3.6, 2)
        if lisiere(x, z) > 0.6 and rng.random() < 0.7:
            continue
        r = rng.uniform(0.012, 0.045) * (1 if rng.random() < 0.85 else 1.8)
        boulder(c, (x, r * 0.15, z), (r * 1.3, r * 0.8, r), int(rng.integers(9999)), 1, 'roc', tints(rng, (0.62, 0.60, 0.57), 0.14, 0.02), cuts=2, rough=0.05, soft=0.9)
    return e


def horizon(size=(2048, 700), seed=4):
    """Brume, collines, sapins et quelques toits pâles, flous comme un lointain."""
    w, h = size
    rng = np.random.default_rng(seed)
    y = np.linspace(0, 1, h)[:, None, None]
    base = np.concatenate([mix(np.array((0.56, 0.66, 0.73)), np.array((0.80, 0.85, 0.87)), np.clip(y / 0.72, 0, 1) ** 1.2)] * w, 1)
    cloud = np.asarray(Image.fromarray((rng.random((9, 24)) * 255).astype('uint8')).resize((w, h), Image.BICUBIC), float)[..., None] / 255
    base = base * (0.965 + 0.07 * cloud)
    img = Image.fromarray((np.clip(base, 0, 1) * 255).astype('uint8'))
    feu = Image.new('L', size, 0)
    ground = int(h * 0.80)
    for layer, (tone, high, blur, trees, roofs) in enumerate((((0.68, 0.75, 0.79), 250, 9, 0, 0), ((0.57, 0.655, 0.69), 170, 7, 90, 0), ((0.45, 0.535, 0.555), 95, 6, 60, 7), ((0.34, 0.42, 0.41), 46, 6, 34, 0))):
        m = Image.new('L', size, 0)
        d = ImageDraw.Draw(m)
        xs = np.arange(0, w + 8, 8)
        ridge = ground - high * (0.55 + 0.45 * sum(np.sin(xs / w * 2 * np.pi * f + rng.uniform(0, 6.28)) / f for f in (1, 2, 3, 5)) / 1.6)
        d.polygon([(0, h), *zip(xs.tolist(), ridge.tolist()), (w, h)], fill=255)
        for _ in range(trees):
            x = rng.uniform(0, w)
            t = rng.uniform(46, 105) * (0.75 + layer * 0.35)
            foot = float(np.interp(x, xs, ridge)) + 12
            for q in range(6):
                a = foot - t * (0.10 + q * 0.145)
                half = t * 0.19 * (1 - q / 6.6) * rng.uniform(0.86, 1.12)
                d.polygon([(x - half, a), (x + half, a), (x, a - t * 0.30)], fill=255)
            d.rectangle((x - 2, foot - t * 0.16, x + 2, foot), fill=255)
        for _ in range(roofs):
            x = rng.uniform(0.04, 0.96) * w
            foot, a, b = float(np.interp(x, xs, ridge)) + 16, rng.uniform(38, 62), rng.uniform(40, 64)
            d.rectangle((x - a, foot - b, x + a, foot + 6), fill=255)
            d.polygon([(x - a * 1.18, foot - b), (x + a * 1.18, foot - b), (x + a * 0.2, foot - b * 2.15), (x - a * 0.2, foot - b * 2.15)], fill=255)
            d.rectangle((x + a * 0.45, foot - b * 2.3, x + a * 0.62, foot - b), fill=255)
            ImageDraw.Draw(feu).rectangle((x - a * 0.34, foot - b * 0.70, x - a * 0.12, foot - b * 0.34), fill=255)
            ImageDraw.Draw(feu).rectangle((x + a * 0.20, foot - b * 0.70, x + a * 0.42, foot - b * 0.34), fill=235)
        m = m.filter(ImageFilter.GaussianBlur(blur))
        img.paste(tuple(int(c * 255) for c in tone), (0, 0), m)
        haze = np.clip((np.arange(h) - (ground - high * 0.5)) / 150, 0, 1)[:, None] * 0.70                     # la brume monte du sol
        a = np.asarray(img, float)
        a = a * (1 - haze[..., None]) + np.array((0.74, 0.79, 0.80)) * 255 * haze[..., None]
        img = Image.fromarray(a.astype('uint8'))
    day = np.asarray(img.filter(ImageFilter.GaussianBlur(3)), float) / 255
    low = np.clip((np.arange(h) - ground * 0.90) / (ground * 0.10), 0, 1)[:, None, None]                        # au pied du lointain, une seule brume
    day = mix(day, day[ground].mean(0), low)
    lum = day.mean(-1, keepdims=True)
    night = (lum ** 1.5) * np.array((0.105, 0.150, 0.235)) * 1.15
    glow = np.asarray(feu.filter(ImageFilter.GaussianBlur(5)), float)[..., None] / 255
    wide = np.asarray(feu.filter(ImageFilter.GaussianBlur(34)), float)[..., None] / 255
    night = night + glow * np.array((1.0, 0.58, 0.20)) * 0.9 + wide * np.array((1.0, 0.50, 0.16)) * 0.8
    haut = np.arange(h)[:, None, None] / ground                                                                 # le soir : un ciel lilas qui s'embrase au ras des collines
    ciel = np.stack([np.interp(haut, (0, 0.45, 0.78, 1.0), q) for q in ((0.34, 0.62, 0.93, 0.95), (0.39, 0.53, 0.66, 0.62), (0.56, 0.66, 0.60, 0.52))], -1)[:, :, 0]
    part = np.clip(lum / base.mean(-1, keepdims=True), 0, 1.1)
    loin = np.clip((1 - part) / 0.34, 0, 1)
    soir = mix(ciel * part ** 1.2, np.array((0.36, 0.32, 0.45)), loin * 0.86)
    soir = mix(soir, np.array((0.49, 0.42, 0.49)), low) + glow * np.array((1.0, 0.62, 0.26)) * 0.5
    return [Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')) for a in (day, night, soir)]


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    e = herbes()
    e.shade(cell=0.06, strength=0.5, least=0.5)
    e.write(out, IMAGES, {})
    V.make(IMAGES, [m for m in ('terre', 'gazon', 'herbe', 'roc') if not os.path.exists(os.path.join(IMAGES, m + '_a.png'))])
    for name, im in zip(('horizon', 'nuit', 'soir'), horizon()):
        im.save(os.path.join(out, name + '.png'))
