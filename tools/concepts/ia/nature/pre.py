"""Le pré des photos d'arbres : des touffes d'herbe et quelques cailloux sur trente mètres (pre.glb). python pre.py <dossier>"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../village')]

import numpy as np  # noqa: E402

from atelier import IMAGES, Objet, boulder, tints, tufts  # noqa: E402


def pre():
    e = Objet('pre', 9)
    rng = np.random.default_rng(21)
    r = 30 * np.sqrt(rng.random(15000))
    a = rng.uniform(0, 2 * np.pi, len(r))
    p = np.stack([r * np.cos(a), 0 * r, r * np.sin(a)], 1)
    lush = 0.5 + 0.5 * np.sin(p[:, 0] * 0.55 + 1.0) * np.sin(p[:, 2] * 0.47 + 0.6) + 0.25 * np.sin(p[:, 0] * 1.3 - p[:, 2] * 0.9)
    keep = rng.random(len(r)) < (0.22 + 0.55 * np.clip(lush, 0, 1)) * np.clip(1.35 - r / 30, 0.2, 1)
    p, lush = p[keep], lush[keep]
    b = e.partie('herbes')
    for lo, hi, size, wide in ((-9, 0.35, (0.10, 0.20), (1.2, 2.0)), (0.35, 0.75, (0.18, 0.34), (1.0, 1.6)), (0.75, 9, (0.28, 0.52), (0.8, 1.3))):
        here = (lush >= lo) & (lush < hi)
        tufts(b, p[here], size, rng, tint=(0.66, 0.71, 0.58), wide=wide, cards=2)
    c = e.partie('cailloux')
    for _ in range(60):
        q, t = 14 * np.sqrt(rng.random()), rng.uniform(0, 6.28)
        s = rng.uniform(0.04, 0.13)
        boulder(c, (q * np.cos(t), s * 0.12, q * np.sin(t)), (s * 1.3, s * 0.8, s), int(rng.integers(9999)), 1, 'roc', tints(rng, (0.62, 0.61, 0.59), 0.12, 0.02), cuts=3, rough=0.05, soft=0.8)
    return e


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    pre().write(out, IMAGES, {})
