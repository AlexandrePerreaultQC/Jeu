"""Pattes à sabots : sangliers et cervidés (deux doigts, ergots) et chevaux (un sabot)."""
import numpy as np

import atelier as At
from atelier import F, L, vol


def onglons(x, z, width=.030, length=.075, high=.040, splay=.10, stem=.026, dew=.046, rise=.052, pas=.0026, lean=0.0):
    """Pied fourchu : deux onglons pointus, ergots derrière, paturon. x, z : la pose. lean : le
    paturon part en avant (+) ou en arrière. Symétrique en travers. Rend le volume."""
    f = vol((x - width * 2.6, x + width * 2.6), (-.02, max(rise, dew) + .035), (z - length * 1.5, z + length * 1.1), pas)
    f.loft([(x, rise, z + lean * .6), (x, (rise + high) / 2, z + lean * .4 - .002), (x, high * .92, z - length * .10)], [stem * .80, stem * 1.02, width * .98], [stem * .80, stem * 1.05, width * 1.0], [stem * .85, stem * 1.10, width * .9], .010, 14, up=(0, 0, -1))
    for sx in (1, -1):
        w = width * .54
        f.loft([(x + sx * width * .50, high * .92, z + length * .10), (x + sx * width * .60, high * .55, z - length * .26), (x + sx * width * (.60 + splay * 1.5), high * .20, z - length * .62), (x + sx * width * (.56 + splay * 1.7), high * .06, z - length * .84)],
               [w, w * 1.04, w * .72, w * .26], [high * .50, high * .48, high * .26, high * .10], [high * .62, high * .62, high * .30, high * .10], .006, 18, up=(0, 1, 0))
        f.path([(x + sx * width * .52, dew, z + lean * .6 + length * .20), (x + sx * width * .66, dew - .012, z + lean * .6 + length * .36), (x + sx * width * .72, dew - .030, z + lean * .6 + length * .42)], [width * .26, width * .30, width * .12], .005, 10)
    f.stroke([(x, high * 1.0, z - length * .50), (x, high * .45, z - length * .72), (x, high * .1, z - length * .9)], width * .16, width * .30, 0, .2, 10)
    f.shape(lambda X, Y, Z: -Y, (x - .3, -.05, z - .4), (x + .3, .012, z + .4), .0015, 'keep')
    return f


def corne_sabot(line, dark=(34, 29, 27), light=(78, 68, 58), slope=0.0, z0=0.0, soft=.006):
    """Peinture de la corne sous une ligne (hauteur line au droit de z0, pente slope vers l'arrière)."""
    dark, light = np.asarray(dark, F), np.asarray(light, F)

    def paint(t, c, h):
        y = t.P[:, 1] - (t.P[:, 2] - F(z0)) * F(slope)
        wave = .0035 * L.fbm(t.P, 60, 2, 3)
        m = L.step(line + soft * .4, line - soft * .6, y + wave)
        ring = L.fbm(np.stack([t.P[:, 0] * 8, y * 260, t.P[:, 2] * 8], 1).astype(F), 1.0, 2, 5)
        grain = L.fbm(np.stack([t.P[:, 0] * 220, y * 12, t.P[:, 2] * 220], 1).astype(F), 1.0, 2, 6)
        k = np.clip(.35 + .35 * ring + .40 * grain + .45 * L.step(line * .5, 0, y), 0, 1)
        horn = L.mix(dark, light, k) * (1 - .45 * L.step(.004, 0, t.P[:, 1]))[:, None]
        c = L.mix(c, horn, m)
        h = h * (1 - m) + m * (.00035 * ring + .0003 * grain)
        return c, h.astype(F)
    return paint
