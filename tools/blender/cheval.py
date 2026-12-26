"""Le cheval (et le poney, le coursier, le destrier) : tronc, encolure, tête, jambes, crins.
betes.py appelle ces fonctions pour les bêtes de selle ; les cotes viennent toujours de SHAPES
(animal_view.gd). Repère : y vers le haut, -z devant, x de côté, mètres.
Tout est fait de boules alignées puis fondues : pas d'angle à deviner, on règle des tableaux."""
import math
from forme import *

# Tronc, de l'avant (-1, la pointe de l'épaule) à l'arrière (1, la fesse) :
# [place, haut (parts de la hauteur du corps sous le dos), part du garrot, bas (parts au-dessus
#  du passage de sangle), demi-largeur (part)].
TRUNK = [[-0.95, 0.36, 0.0, 0.40, 0.50], [-0.84, 0.14, 0.4, 0.14, 0.76], [-0.66, 0.0, 1.0, 0.03, 0.88],
         [-0.42, 0.01, 0.55, 0.0, 0.96], [-0.12, 0.06, 0.1, 0.02, 1.0], [0.18, 0.07, 0.0, 0.06, 1.0],
         [0.44, 0.045, 0.0, 0.13, 0.94], [0.66, 0.0, 0.0, 0.16, 1.0], [0.85, 0.06, 0.0, 0.22, 0.94],
         [1.00, 0.24, 0.0, 0.36, 0.62]]
# Muscles posés sur le tronc, des deux côtés : de [x, y, z] à [x, y, z], rayons [x, y, z] aux
# deux bouts. x en parts de la demi-largeur, y en parts de la hauteur du corps depuis le
# passage de sangle, z en parts de la demi-longueur, rayons dans les mêmes parts.
MUSCLES = [
    [[0.54, 0.74, -0.58], [0.52, 0.34, -0.80], [0.40, 0.20, 0.16], [0.34, 0.17, 0.13]],  # épaule
    [[0.54, 0.16, -0.72], [0.54, 0.04, -0.70], [0.28, 0.15, 0.12], [0.25, 0.11, 0.10]],  # coude
    [[0.50, 0.68, 0.62], [0.52, 0.42, 0.64], [0.58, 0.38, 0.36], [0.56, 0.32, 0.30]],    # croupe et cuisse
    [[0.52, 0.34, 0.62], [0.52, -0.04, 0.70], [0.44, 0.24, 0.22], [0.30, 0.14, 0.14]],   # cuisse, jusqu'au grasset
    [[0.34, 0.68, 0.95], [0.40, 0.06, 0.86], [0.30, 0.16, 0.12], [0.26, 0.14, 0.11]],    # fesse
]
# Jambes : [descente (part de la pièce), demi-largeur, demi-épaisseur (parts de la grosseur),
# décalage vers l'arrière (part de la grosseur)].
FORE_UP = [[-0.10, 1.10, 1.55, 0.2], [0.15, 1.20, 1.62, 0.0], [0.50, 0.95, 1.15, 0.0], [0.85, 0.72, 0.80, 0.0], [1.0, 0.80, 0.84, 0.0]]
FORE_LOW = [[0.0, 0.82, 0.86, 0.0], [0.10, 0.78, 0.80, -0.06], [0.22, 0.52, 0.60, 0.0], [0.62, 0.50, 0.58, 0.0],
            [0.74, 0.66, 0.74, 0.14], [0.86, 0.54, 0.58, -0.10], [0.97, 0.66, 0.70, -0.32]]
HIND_UP = [[-0.12, 1.35, 2.7, 0.0], [0.12, 1.35, 2.5, 0.0], [0.45, 1.0, 1.65, 0.12], [0.80, 0.74, 1.05, 0.22], [1.0, 0.76, 0.98, 0.20]]
HIND_LOW = [[0.0, 0.78, 1.0, 0.20], [0.10, 0.72, 0.88, 0.16], [0.22, 0.54, 0.66, 0.08], [0.62, 0.52, 0.62, 0.0],
            [0.74, 0.66, 0.74, 0.14], [0.86, 0.54, 0.58, -0.10], [0.97, 0.66, 0.70, -0.32]]
SOCK_FROM = 0.40   # la balzane ou la jambe sombre commence à cette part de la pièce du bas
HEAD_DROP = 0.86   # la tête pend de tant sous l'horizontale (rad)


def trunk(s):
    """Les formes du tronc, à fondre."""
    w, lo, d, z, up = s['wide'] / 2, s['leg'], s['deep'], s['long'] / 2, s['hump']
    hi = lo + d
    rows = []
    for f, top, wither, low, wide in TRUNK:
        a, b = hi - d * top + up * wither, lo + d * low
        rows.append([0, (a + b) / 2, z * f, w * wide, (a - b) / 2, z * 0.17])
    out = chain(rows, 5, 3)
    for side in (-1, 1):
        for a, b, ra, rb in MUSCLES:
            at = lambda p: [side * w * p[0], lo + d * p[1], z * p[2]]
            size = lambda r: [w * r[0], d * r[1], z * r[2]]
            out += chain([at(a) + size(ra), at(b) + size(rb)], 4, 3)
    return out


def tail(s, mane):
    """La queue : le tronçon, puis les crins qui tombent jusque sous le jarret."""
    lo, z = s['leg'], s['long'] / 2
    hi = lo + s['deep']
    end = lo * 0.42
    dock = chain([[0, hi - 0.10, z * 0.93, 0.05, 0.05, 0.06], [0, hi - 0.16, z + 0.10, 0.055, 0.06, 0.06], [0, hi - 0.30, z + 0.17, 0.06, 0.09, 0.06]], 5)
    hair = []
    for x, back, short in ((0.0, 0.0, 0.0), (-0.035, -0.025, 0.07), (0.035, -0.02, 0.05), (-0.015, 0.03, 0.12), (0.02, 0.035, 0.10)):
        hair += chain([[x * 0.5, hi - 0.26, z + 0.16 + back * 0.4, 0.045, 0.10, 0.045], [x, (hi + end) / 2, z + 0.21 + back, 0.050, 0.16, 0.048],
                       [x * 1.3, end + 0.16 + short, z + 0.20 + back, 0.036, 0.15, 0.034], [x * 1.4, end + short, z + 0.185 + back, 0.012, 0.06, 0.012]], 5)
    return [paint(fuse(dock + hair, 520, 0.011, 3), mane)]


def leg(s, hind, full, knee, t, m, dark_leg):
    """Le haut, le bas et le sabot d'une jambe ; dark_leg : matière de la jambe sombre ou de
    la balzane, ou None."""
    foot = full - knee
    up_rows, low_rows = (HIND_UP, HIND_LOW) if hind else (FORE_UP, FORE_LOW)
    ring = lambda r, length, grow=1.0: [0, -length * r[0], t * r[3], t * r[1] * grow, length * 0.08, t * r[2] * grow]
    upper = chain([ring(r, knee) for r in up_rows], 6)
    lower = chain([ring(r, foot) for r in low_rows], 6)
    if hind: # la pointe du jarret
        lower.append(ball((0, 0.02, t * 1.02), (t * 0.40, foot * 0.11, t * 0.42)))
    else:    # le genou, plat et large devant
        lower.append(ball((0, -foot * 0.04, -t * 0.42), (t * 0.74, foot * 0.09, t * 0.46)))
    voxel = max(0.006, t * 0.13)
    top = [paint(fuse(upper, 300, voxel, 3), m['limb'])]
    low = [paint(fuse(lower, 320, voxel, 3), m['limb'])]
    if dark_leg is not None:
        cover = chain([ring(r, foot, 1.07) for r in low_rows if r[0] >= SOCK_FROM], 6)
        low.append(paint(fuse(cover, 160, voxel, 2), dark_leg))
    wall = [[0, t * 1.02, t * 1.22, 0, -t * 0.36], [0.035, t * 0.95, t * 1.10, 0, -t * 0.27], [min(0.085, s['leg'] * 0.12), t * 0.74, t * 0.82, 0, -t * 0.10]]
    return top, low, [paint(loft(wall, 14), m['horn'])]


def head(s, m):
    """Encolure et tête, depuis l'attache du cou : encolure épaisse à la base et arquée, gorge
    fine, tête longue portée vers le bas, ganaches, chanfrein droit, naseaux, paupières."""
    out_, rise = s['neck']
    w, d = s['wide'] / 2, s['deep']
    hw, h, l = s['head'][0] / 2, s['head'][1], s['head'][2]
    sw, sh, sl = s['snout'][0] / 2, s['snout'][1], s['snout'][2]
    long = l + sl
    poll = (0, rise, -out_)
    along = (0, -math.sin(HEAD_DROP), -math.cos(HEAD_DROP)) # de la nuque au bout du nez
    brow = (0, math.cos(HEAD_DROP), -math.sin(HEAD_DROP))   # du côté du chanfrein
    at = lambda f, up=0.0, x=0.0: (x, poll[1] + along[1] * f * long + brow[1] * up, poll[2] + along[2] * f * long + brow[2] * up)
    neck = chain([[0, -d * 0.16, 0.14, w * 0.70, d * 0.40, d * 0.30],
                  [0, rise * 0.24, -out_ * 0.20, w * 0.54, d * 0.33, d * 0.29],
                  [0, rise * 0.56 + 0.03, -out_ * 0.50, hw * 1.12, h * 0.74, h * 0.64],
                  [0, rise * 0.84 + 0.03, -out_ * 0.82, hw * 0.92, h * 0.52, h * 0.47],
                  [0, rise * 0.98, -out_ * 0.98, hw * 0.84, h * 0.42, h * 0.40]], 7)
    skull = chain([[*at(0.05, h * 0.03), hw * 0.86, h * 0.40, h * 0.40],
                   [*at(0.28, h * 0.02), hw * 0.98, h * 0.44, h * 0.42],
                   [*at(0.50, h * 0.06), hw * 0.78, h * 0.33, h * 0.33],
                   [*at(0.72, h * 0.06), sw * 0.84, sh * 0.44, sh * 0.44],
                   [*at(0.88, h * 0.03), sw * 0.86, sh * 0.44, sh * 0.42],
                   [*at(0.96, 0.0), sw * 0.96, sh * 0.48, sh * 0.42]], 7)
    for side in (-1, 1):
        skull += chain([[*at(0.16, -h * 0.16, side * hw * 0.52), hw * 0.44, h * 0.32, h * 0.30], [*at(0.34, -h * 0.20, side * hw * 0.48), hw * 0.40, h * 0.26, h * 0.26]], 3) # ganache
        skull.append(ball(at(0.26, h * 0.30, side * hw * 0.66), (hw * 0.32, h * 0.10, h * 0.14)))    # arcade
        skull += chain([[*at(0.36, h * 0.10, side * hw * 0.80), hw * 0.16, h * 0.07, h * 0.07], [*at(0.62, h * 0.02, side * sw * 0.86), sw * 0.16, h * 0.05, h * 0.05]], 4) # crête de la joue
        skull.append(ball(at(0.965, sh * 0.16, side * sw * 0.60), (sw * 0.46, sh * 0.30, sh * 0.26))) # naseau
    skull.append(ball(at(0.92, -sh * 0.36), (sw * 0.66, sh * 0.24, sh * 0.30))) # lèvre du bas
    out = [paint(fuse(neck + skull, 2200, max(0.007, h * 0.032), 4), m['face'])]
    out.append(paint(ball(at(1.0, -sh * 0.06), (sw * 0.99, sh * 0.50, sh * 0.34), detail=3), m['sock'])) # bout du nez sombre
    er = h * 0.085
    for side in (-1, 1):
        out.append(paint(ball(at(0.985, sh * 0.20, side * sw * 0.76), (sw * 0.17, sh * 0.16, sh * 0.11), detail=2), m['dark']))
        eye = at(0.27, h * 0.15, side * hw * 0.90)
        out.append(paint(ball(eye, (er, er, er * 1.15), detail=2), m['dark']))
        out.append(paint(ball((eye[0] - side * er * 0.25, eye[1] + er * 0.55, eye[2] + er * 0.1), (er * 0.95, er * 0.62, er * 1.25), detail=2), m['face'])) # paupière
        out.append(paint(ball((eye[0] + side * er * 0.7, eye[1] + er * 0.1, eye[2] - er * 0.5), (er * 0.24,) * 3, detail=1), m['glint']))
        out += m['ear'](at(0.02, h * 0.32, side * hw * 0.56), h * 0.56, h * 0.15, side * 0.16, m['face'], -0.30)
    out.append(paint(ball(at(0.90, -sh * 0.32), (sw * 0.84, sh * 0.03, sh * 0.22), detail=2), m['dark'])) # bouche
    # Crinière : une nappe de crins qui tombe d'un côté de l'encolure, frangée ; un toupet.
    crest = [(0, d * 0.28, 0.18), (0, rise * 0.30 + d * 0.33, -out_ * 0.16), (0, rise * 0.62 + h * 0.76, -out_ * 0.48), (0, rise * 0.88 + h * 0.56, -out_ * 0.82), (0, rise + h * 0.44, -out_ * 0.98)]
    sheet, fringe = [], []
    n = 16
    for k in range(n + 1):
        f = k / n * (len(crest) - 1)
        i = min(int(f), len(crest) - 2)
        c = mix(crest[i], crest[i + 1], f - i)
        half = hw * 0.95 + (w * 0.66 - hw * 0.95) * (1 - k / n) ** 1.5 # demi-largeur de l'encolure ici
        drop = (0.30 + 0.05 * ((k * 7) % 3) / 2) * (1.0 - 0.35 * k / n)
        tip = (half + 0.022, c[1] - drop, c[2] + 0.07)
        sheet += chain([[0.0, c[1] - 0.01, c[2], 0.030, 0.05, 0.06], [half * 0.75, c[1] - drop * 0.35, c[2] + 0.03, 0.022, 0.07, 0.065], [tip[0], tip[1] + 0.05, tip[2], 0.016, 0.07, 0.05]], 4)
        fringe.append(spike((tip[0] - 0.002, tip[1] + 0.07, tip[2]), (tip[0] - 0.010, tip[1] - 0.09, tip[2] + 0.02), 0.024, 5))
    lock = chain([[*at(0.0, h * 0.46), hw * 0.45, 0.03, 0.035], [*at(0.16, h * 0.47), hw * 0.50, 0.03, 0.03], [*at(0.30, h * 0.42), hw * 0.30, 0.02, 0.02]], 4)
    out.append(paint(fuse(sheet + lock, 900, 0.009, 3), m['mane']))
    fringe += [spike(at(0.26, h * 0.44, x), at(0.40 - abs(x) * 2.5, h * 0.36, x * 1.6), 0.022, 4) for x in (-0.03, 0.0, 0.03)]
    out.append(paint(join(fringe, 'franges'), m['mane']))
    # Licol : muserolle, têtière, montants, anneaux.
    ring = lambda f, rx, ry: [ball((rx * math.cos(a), at(f, ry * math.sin(a))[1], at(f, ry * math.sin(a))[2]), (0.010, 0.010, 0.012), detail=1) for a in [math.tau * k / 28 for k in range(28)]]
    out.append(paint(fuse(ring(0.70, sw * 1.10, sh * 0.60), 150, 0.008, 1), m['leather']))
    out.append(paint(fuse(ring(0.09, hw * 1.0, h * 0.48), 170, 0.009, 1), m['leather']))
    for side in (-1, 1):
        out.append(paint(fuse(chain([[*at(0.09, 0.0, side * hw * 1.0), 0.007, 0.011, 0.011], [*at(0.40, 0.0, side * hw * 0.98), 0.007, 0.011, 0.011], [*at(0.70, 0.0, side * sw * 1.10), 0.007, 0.011, 0.011]], 9), 80, 0.007, 1), m['leather']))
        out.append(paint(ball(at(0.70, -sh * 0.10, side * sw * 1.14), (0.010, 0.022, 0.022), detail=2), m['brass']))
    if 'bard' in s: # chanfrein de fer
        mask = fuse(chain([[*at(0.14, h * 0.26), hw * 0.84, h * 0.24, h * 0.24], [*at(0.44, h * 0.22), hw * 0.66, h * 0.20, h * 0.20], [*at(0.78, h * 0.16), sw * 0.84, sh * 0.26, sh * 0.26]], 5), 260, 0.012, 2)
        out += [paint(mask, m['plate']), paint(spike(at(0.20, h * 0.42), at(0.34, h * 0.95), 0.024, 6), m['brass'])]
    return out
