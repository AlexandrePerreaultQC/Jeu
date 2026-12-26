"""Les animaux : tronc, tête et pattes de chaque bête (src/view/animal_view.gd les anime).
python betes.py <dossier>
Les cotes viennent de SHAPES dans animal_view.gd : une seule source. Pelage, crins et tapis sont
peints en gris : le jeu leur donne la couleur de la robe."""
import math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *

OUT = os.path.abspath(sys.argv[1])
VIEW = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../src/view/animal_view.gd')
clear()
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
GREY = (C(100, 100, 100), C(156, 156, 156))
dark = matter('noir', C(26, 22, 22), C(52, 44, 42), 20, ao=1.0)
horn = matter('corne', C(48, 40, 36), C(88, 74, 64), 24, grain=0.4)
white = matter('blanc', C(206, 200, 188), C(240, 236, 226), 26, (1, 0.4, 1), grain=0.5)
sock = matter('chaussette', C(34, 26, 24), C(70, 54, 48), 30, (1, 1, 0.3), grain=0.5)
bone = matter('os', C(150, 128, 92), C(214, 198, 160), 18, grain=0.4, ao=1.5)
amber = matter('ambre', C(206, 140, 30), C(240, 184, 60), 40, ao=0.4)
glint = matter('eclat', C(240, 240, 240), C(255, 255, 255), 10, ao=0.1)
inner = matter('creux', C(120, 78, 70), C(162, 112, 100), 20)
mane = matter('crins', C(84, 84, 84), C(170, 170, 170), 46, (3, 3, 0.35), grain=0.45)
bristle = matter('soies', C(34, 26, 22), C(76, 58, 48), 40, (3, 3, 0.4), grain=0.5)
rug = matter('tapis', *GREY, 10, weave=0.16, grain=0.35)
leather = matter('cuir', C(66, 42, 26), C(116, 78, 48), 13, grain=0.35, ao=1.5)
brass = matter('metal_laiton', C(140, 98, 42), C(206, 160, 82), 26, grain=0.35)
plate = matter('metal_plaque', C(92, 98, 108), C(146, 152, 162), 14, grain=0.4, ao=1.5)

source = open(VIEW, encoding='utf8').read()
block = source[source.index('const SHAPES := {') + len('const SHAPES := '):]
block = block[:block.index('\n}') + 2]
block = re.sub(r'#.*', '', block)
SHAPES = {k: v for k, v in eval(block, {'Color': lambda *c: c}).items() if 'form' not in v}
HOOVED = ('deer', 'boar', 'pony', 'horse', 'courser', 'warhorse')
# Tronc : [place sur la longueur, relevé du ventre, part de la bosse, creux du dos, largeur].
BODY = [[-0.93, 0.26, 0.6, 0.14, 0.52], [-0.70, 0.02, 1.0, 0.0, 0.88], [-0.28, 0.02, 0.72, 0.01, 0.98], [0.16, 0.12, 0.30, 0.03, 0.88], [0.62, 0.06, 0.0, 0.0, 0.94], [0.92, 0.24, 0.0, 0.12, 0.62]]
# Canidés : poitrail profond, ventre relevé vers l'arrière.
CANINE_BODY = [[-0.93, 0.22, 0.6, 0.14, 0.55], [-0.68, 0.0, 1.0, 0.0, 0.92], [-0.28, 0.04, 0.7, 0.02, 0.98], [0.18, 0.26, 0.3, 0.04, 0.80], [0.62, 0.30, 0.0, 0.02, 0.84], [0.92, 0.36, 0.0, 0.14, 0.58]]
# Ours : bosse des épaules, dos qui redescend, croupe ronde et basse.
BEAR_BODY = [[-0.95, 0.22, 0.5, 0.20, 0.62], [-0.66, 0.0, 1.0, 0.0, 0.96], [-0.25, 0.0, 0.75, 0.0, 1.0], [0.20, 0.04, 0.3, 0.02, 1.0], [0.62, 0.04, 0.0, 0.05, 0.98], [0.93, 0.22, 0.0, 0.24, 0.74]]
# Lapin : en boule, le dos rond qui monte vers la croupe.
RABBIT_BODY = [[-0.92, 0.30, 0.0, 0.30, 0.55], [-0.62, 0.10, 0.0, 0.16, 0.80], [-0.15, 0.0, 0.6, 0.02, 0.98], [0.35, 0.0, 1.0, 0.0, 1.06], [0.75, 0.04, 0.7, 0.06, 1.0], [0.96, 0.22, 0.0, 0.30, 0.66]]
# Pattes : [descente, recul, demi-largeur, demi-épaisseur], en parts de la longueur et de la grosseur.
FORELEG = [[-0.10, 0.0, 1.0, 1.5], [0.10, 0.0, 1.25, 1.6], [0.30, 0.0, 1.0, 1.15], [0.50, -0.015, 0.80, 0.90], [0.57, -0.02, 0.92, 1.02], [0.68, -0.008, 0.62, 0.68], [0.86, 0.0, 0.62, 0.68], [0.92, 0.0, 0.80, 0.90]]
HINDLEG = [[-0.10, 0.0, 1.1, 1.9], [0.12, -0.01, 1.35, 2.0], [0.30, -0.035, 1.1, 1.45], [0.46, 0.045, 0.80, 1.0], [0.56, 0.09, 0.80, 1.0], [0.68, 0.075, 0.62, 0.72], [0.86, 0.015, 0.62, 0.70], [0.92, 0.0, 0.80, 0.90]]
# Pattes plus longues que la hauteur de l'épaule (SLACK) : debout, elles sont déjà un peu pliées.
# KNEE : part de la patte au-dessus du genou ou du jarret. Les mêmes que LEG_PARTS dans animal_view.gd.
LEG_SLACK = {'avant': 1.02, 'arriere': 1.09}
LEG_KNEE = {'avant': 0.52, 'arriere': 0.50}
beasts = []


def ear(foot, high, half, lean, fur, back=0.0):
    rings = [[0, half * 0.75, half * 0.5, 0, 0], [high * 0.3, half, half * 0.5, 0, 0], [high * 0.7, half * 0.6, half * 0.32, 0, 0], [high, half * 0.08, half * 0.08, 0, 0]]
    out = [paint(loft(rings, 8), fur), paint(ball((0, high * 0.40, -half * 0.42), (half * 0.55, high * 0.34, half * 0.16), detail=2), inner)]
    turn = Matrix.Translation(vec(foot)) @ Euler((back, lean, 0)).to_matrix().to_4x4()
    for ob in out:
        ob.data.transform(turn)
    return out


def wraps(z0, z1, w, cy, half, low, grow, material, rows=5, seg=16, flare=0.0, round_low=True):
    """Étoffe ou plaque posée sur le dos et qui descend jusqu'à low de chaque côté."""
    verts, faces = [], []
    for r in range(rows + 1):
        z = z0 + (z1 - z0) * r / rows
        line = []
        for k in range(seg + 1):
            a = math.pi * (k / seg - 0.5) # d'un flanc à l'autre
            line.append(((w + grow) * math.sin(a), cy + (half + grow) * math.cos(a)))
        left = [(-(w + grow) - flare * f, cy + (low - cy) * f) for f in (1.0, 0.66, 0.33)]
        right = [(w + grow + flare * f, cy + (low - cy) * f) for f in (0.33, 0.66, 1.0)]
        verts += [(x, y, z) for x, y in left + line + right]
    n = seg + 7
    faces = [(r * n + k, r * n + k + 1, (r + 1) * n + k + 1, (r + 1) * n + k) for r in range(rows) for k in range(n - 1)]
    ob = mesh('housse', verts, faces)
    apply(ob, 'SOLIDIFY', thickness=0.016, offset=0.0)
    return paint(ob, material)


# Chevaux. Tronc : garrot marqué, dos un peu creux, croupe ronde, poitrail profond, flanc relevé.
HORSE_BODY = [[-0.97, 0.34, 0.2, 0.26, 0.50], [-0.74, 0.05, 1.0, 0.0, 0.84], [-0.38, 0.0, 0.45, 0.06, 0.97], [0.04, 0.05, 0.0, 0.04, 1.0], [0.44, 0.17, 0.0, 0.03, 0.93], [0.74, 0.14, 0.25, 0.0, 1.0], [0.96, 0.34, 0.0, 0.17, 0.66]]
# Jambes : avant-bras et cuisse musclés, genou et jarret marqués, canon fin, boulet, paturon.
HORSE_FORE = [[-0.10, 0.0, 1.20, 1.7], [0.08, 0.0, 1.22, 1.7], [0.26, 0.0, 1.02, 1.38], [0.42, 0.0, 0.80, 1.0], [0.50, 0.0, 0.88, 1.0], [0.56, 0.0, 0.80, 0.90], [0.64, 0.0, 0.55, 0.62], [0.84, 0.0, 0.54, 0.62], [0.90, 0.0, 0.72, 0.82], [0.95, 0.0, 0.60, 0.70]]
HORSE_HIND = [[-0.10, 0.0, 1.30, 2.1], [0.10, 0.0, 1.35, 2.2], [0.28, 0.0, 1.10, 1.75], [0.42, 0.0, 0.85, 1.22], [0.49, 0.0, 0.82, 1.10], [0.56, 0.0, 0.76, 0.98], [0.64, 0.0, 0.56, 0.66], [0.84, 0.0, 0.54, 0.64], [0.90, 0.0, 0.72, 0.82], [0.95, 0.0, 0.60, 0.70]]
# Quel tronc pour quelle bête (BODY sinon), et de combien son cou est plus gros à la base.
BODIES = {'wolf': CANINE_BODY, 'fox': CANINE_BODY, 'bear': BEAR_BODY, 'rabbit': RABBIT_BODY,
          'pony': HORSE_BODY, 'horse': HORSE_BODY, 'courser': HORSE_BODY, 'warhorse': HORSE_BODY}
NECKS = {'deer': 1.5, 'bear': 1.3}
HEAD_DROP = 0.82 # la tête pend de tant sous l'horizontale (rad)


def horse_head(s, face):
    """Encolure et tête d'un cheval, depuis l'attache du cou : encolure épaisse à la base et
    arquée, tête longue portée vers le bas, ganaches, chanfrein droit, naseaux."""
    out_, rise = s['neck']
    w, d = s['wide'] / 2, s['deep']
    hw, h, l = s['head'][0] / 2, s['head'][1], s['head'][2]
    sw, sh, sl = s['snout'][0] / 2, s['snout'][1], s['snout'][2]
    long = l + sl
    poll = (0, rise, -out_)
    along = (0, -math.sin(HEAD_DROP), -math.cos(HEAD_DROP)) # de la nuque au bout du nez
    brow = (0, math.cos(HEAD_DROP), -math.sin(HEAD_DROP))   # du côté du chanfrein
    at = lambda f, up=0.0, x=0.0: (x, poll[1] + along[1] * f * long + brow[1] * up, poll[2] + along[2] * f * long + brow[2] * up)
    neck = chain([[0, -d * 0.16, 0.10, w * 0.66, d * 0.40, d * 0.34],
                  [0, rise * 0.30 + 0.02, -out_ * 0.26, w * 0.50, d * 0.30, d * 0.27],
                  [0, rise * 0.66 + 0.03, -out_ * 0.60, hw * 1.02, h * 0.66, h * 0.58],
                  [0, rise * 0.97, -out_ * 0.95, hw * 0.90, h * 0.50, h * 0.46]], 6)
    skull = chain([[*at(0.06, h * 0.02), hw * 0.88, h * 0.42, h * 0.42],
                   [*at(0.30, 0.0), hw * 0.98, h * 0.46, h * 0.44],
                   [*at(0.58, h * 0.03), hw * 0.74, h * 0.33, h * 0.33],
                   [*at(0.82, h * 0.03), sw * 0.86, sh * 0.44, sh * 0.44],
                   [*at(0.95, 0.0), sw * 0.98, sh * 0.50, sh * 0.46]], 6)
    for side in (-1, 1):
        skull.append(ball(at(0.24, -h * 0.20, side * hw * 0.50), (hw * 0.46, h * 0.34, h * 0.30))) # ganache
        skull.append(ball(at(0.26, h * 0.30, side * hw * 0.62), (hw * 0.34, h * 0.10, h * 0.14)))  # arcade
        skull.append(ball(at(0.97, sh * 0.16, side * sw * 0.58), (sw * 0.46, sh * 0.30, sh * 0.26))) # naseau
    skull.append(ball(at(0.93, -sh * 0.34), (sw * 0.70, sh * 0.26, sh * 0.30))) # lèvre du bas
    head = [paint(fuse(neck + skull, 900, max(0.008, h * 0.045), 3), face)]
    er = h * 0.088
    for side in (-1, 1):
        head.append(paint(ball(at(0.985, sh * 0.20, side * sw * 0.74), (sw * 0.16, sh * 0.15, sh * 0.10), detail=2), dark))
        eye = at(0.27, h * 0.16, side * hw * 0.90)
        head.append(paint(ball(eye, (er, er, er * 1.15), detail=2), dark))
        head.append(paint(ball((eye[0] + side * er * 0.7, eye[1] + er * 0.4, eye[2] - er * 0.5), (er * 0.26,) * 3, detail=1), glint))
        head += ear(at(0.02, h * 0.34, side * hw * 0.55), h * 0.52, h * 0.15, side * 0.14, face, -0.25)
    head.append(paint(ball(at(0.90, -sh * 0.30), (sw * 0.86, sh * 0.03, sh * 0.22), detail=2), dark)) # bouche
    # Crinière : une crête le long de l'encolure, des mèches qui tombent d'un côté, un toupet.
    crest = [(0, d * 0.26, 0.16), (0, rise * 0.34 + d * 0.30, -out_ * 0.20), (0, rise * 0.70 + h * 0.66, -out_ * 0.56), (0, rise + h * 0.48, -out_ * 0.96)]
    head.append(paint(fuse(chain([[0, c[1] - 0.02, c[2], 0.030, 0.045, 0.045] for c in crest], 14), 500, 0.007, 6), mane))
    locks = []
    n = 22
    for k in range(n):
        f = k / (n - 1) * 3
        i = min(int(f), 2)
        c = mix(crest[i], crest[i + 1], f - i)
        half = hw * 1.0 + (w * 0.62 - hw) * (1 - f / 3) # demi-largeur de l'encolure à cet endroit
        drop = 0.26 + 0.05 * (k % 3) - 0.03 * f
        locks.append(spike((0.0, c[1] + 0.015, c[2]), (half * 0.95 + 0.02, c[1] - drop, c[2] + 0.05 + 0.02 * (k % 2)), 0.050, 5))
        locks.append(spike((0.0, c[1] + 0.012, c[2] + 0.02), (-half * 0.55, c[1] - drop * 0.35, c[2] + 0.05), 0.040, 4))
    locks += [spike(at(0.0, h * 0.46, x), at(0.36 - abs(x) * 2.0, h * 0.44, x * 2.2), 0.034, 4) for x in (-0.03, 0.0, 0.03)]
    head.append(paint(join(locks, 'criniere'), mane))
    # Licol : muserolle, têtière, montants, anneaux.
    ring = lambda f, rx, ry: [ball((rx * math.cos(a), at(f, ry * math.sin(a))[1], at(f, ry * math.sin(a))[2]), (0.011, 0.011, 0.013), detail=1) for a in [math.tau * k / 26 for k in range(26)]]
    head.append(paint(fuse(ring(0.70, sw * 1.12, sh * 0.62), 150, 0.009, 1), leather))
    head.append(paint(fuse(ring(0.10, hw * 1.02, h * 0.50), 170, 0.010, 1), leather))
    for side in (-1, 1):
        head.append(paint(fuse(chain([[*at(0.10, 0.0, side * hw * 1.02), 0.008, 0.012, 0.012], [*at(0.70, 0.0, side * sw * 1.12), 0.008, 0.012, 0.012]], 9), 70, 0.007, 1), leather))
        head.append(paint(ball(at(0.70, -sh * 0.10, side * sw * 1.16), (0.010, 0.024, 0.024), detail=2), brass))
    if 'bard' in s: # chanfrein de fer
        mask = fuse([ball(at(0.24, h * 0.22), (hw * 0.86, h * 0.30, h * 0.34)), ball(at(0.62, h * 0.16), (sw * 0.92, sh * 0.34, long * 0.26), (HEAD_DROP, 0, 0))], 200, 0.013, 2)
        head += [paint(mask, plate), paint(spike(at(0.20, h * 0.42), at(0.34, h * 0.95), 0.024, 6), brass)]
    return head


def part(name, pieces, angle=60):
    ob = join(pieces, name)
    soft(ob, angle)
    beasts.append(ob)


for kind, s in SHAPES.items():
    w, lo, d, z, up = s['wide'] / 2, s['leg'], s['deep'], s['long'] / 2, s['hump']
    hi = lo + d
    size = s['long']
    grain = max(0.011, size * 0.017)
    rider = s['extra'] == 'mane'
    coat = matter('robe_' + kind, *GREY, 13 if size > 0.9 else 26, (1, 0.3, 1) if rider else (1.6, 0.5, 1.6), fine=70 if rider else 46, grain=0.25 if rider else 0.5, ao=1.3,
                  belly=(lo, lo + d * 0.45, 1.12 if rider or kind == 'bear' else 1.45))
    limb = matter('robe_patte_' + kind, *GREY, 18, (1, 1, 0.35), fine=60, grain=0.35, ao=1.2, belly=None)
    face = matter('robe_tete_' + kind, *GREY, 18, (1, 0.5, 1), fine=60, grain=0.3 if rider else 0.45, ao=1.2, belly=(s['neck'][1] - s['head'][1] * 0.35, s['neck'][1] + s['head'][1] * 0.2, 1.1 if rider or kind in ('bear', 'boar') else 1.4))

    # --- Tronc ---
    rows = []
    for f, low, hump, dip, wide in BODIES.get(kind, BODY):
        top, bottom = hi + up * hump - d * dip, lo + d * low
        rows.append([0, (top + bottom) / 2, z * f, w * wide, (top - bottom) / 2, z * 0.20])
    trunk = chain(rows, 4, 3)
    for side in (-1, 1): # épaules et cuisses
        bulk = 1.12 if rider else 1.0
        trunk.append(ball((side * w * 0.48, lo + d * 0.46, -0.35 * size), (w * 0.52 * bulk, d * 0.44 * bulk, size * 0.125 * bulk)))
        trunk.append(ball((side * w * 0.48, lo + d * 0.50, 0.35 * size), (w * 0.56 * bulk, d * 0.47 * bulk, size * 0.145 * bulk)))
    trunk.append(ball((0, hi - d * 0.28, -z * 0.92), (w * 0.62, d * 0.30, z * 0.22))) # naissance du cou
    body = [paint(fuse(trunk, 900 if rider or kind == 'bear' else 620, grain, 4), coat)]
    if s['extra'] in ('ears', 'antlers'):
        r = 0.055 if kind == 'rabbit' else 0.06
        body.append(paint(fuse([ball((0, hi - 0.05, z + 0.02), (r, r * 1.2, r)), ball((0, hi - 0.01, z + 0.05), (r * 0.6, r, r * 0.6))], 120, 0.012, 1), white))
    elif s['extra'] == 'brush':
        t = 0.8 if kind == 'fox' else 1.0
        fat = 1.15 if kind == 'fox' else 0.85
        body.append(paint(fuse(chain([[0, hi - 0.07, z * 0.86, 0.04, 0.045, 0.05], [0, hi - 0.12, z + 0.13 * t, 0.075 * fat, 0.08 * fat, 0.08], [0, hi - 0.26 * t, z + 0.27 * t, 0.075 * fat, 0.085 * fat, 0.075], [0, hi - 0.34 * t, z + 0.33 * t, 0.045, 0.055, 0.045]], 5), 220, 0.014, 2), coat))
        body.append(paint(fuse(chain([[0, hi - 0.33 * t, z + 0.325 * t, 0.058 * fat, 0.062 * fat, 0.055], [0, hi - 0.44 * t, z + 0.38 * t, 0.012, 0.016, 0.012]], 5), 110, 0.010, 1), white if kind == 'fox' else sock))
    elif s['extra'] == 'tusks':
        tufts = []
        for k in range(20):
            f = k / 19
            at = -z * 0.95 + f * z * 1.35
            base = hi + up * (1.0 - f * 0.85) - 0.05
            for side in (-1, 0, 1):
                tufts.append(spike((side * 0.035, base - abs(side) * 0.02, at), (side * 0.055, base + (0.15 - f * 0.07) * (1 - 0.25 * abs(side)), at + 0.085), 0.020, 3))
        body.append(paint(join(tufts, 'soies'), bristle))
        body.append(paint(fuse(chain([[0, hi - 0.10, z * 0.92, 0.022, 0.022, 0.022], [0, hi - 0.28, z + 0.08, 0.013, 0.016, 0.013], [0, hi - 0.36, z + 0.10, 0.028, 0.045, 0.028]], 6), 90, 0.009, 1), bristle))
    elif s['extra'] == 'round':
        body.append(paint(fuse([ball((0, hi - 0.22, z * 1.02), (0.08, 0.09, 0.09))], 80, 0.02, 1), coat))
    if kind in ('wolf', 'bear'): # poils dressés sur l'échine et le poitrail
        tufts = []
        for k in range(26):
            f = k / 25
            at = -z * 0.95 + f * z * 1.1
            base = hi + up * (1.0 - f * 0.75) - 0.035
            for side in (-1, 1):
                tufts.append(spike((side * w * 0.22, base, at), (side * w * 0.40, base + size * 0.030, at + size * 0.075), size * 0.020, 3))
        body.append(paint(join(tufts, 'poils'), coat if kind == 'bear' else sock))
    if rider:
        cy, half = lo + d * 0.5, d * 0.5
        end = lo * 0.58 # la queue tombe jusqu'au jarret
        tail = chain([[0, hi - 0.10, z * 0.93, 0.05, 0.055, 0.055], [0, hi - 0.17, z + 0.13, 0.065, 0.07, 0.06], [0, (hi + end) / 2, z + 0.21, 0.085, 0.16, 0.07], [0, end + 0.12, z + 0.19, 0.06, 0.14, 0.05]], 5)
        body.append(paint(fuse(tail, 240, 0.018, 2), mane))
        body.append(paint(join([spike((0.055 * math.cos(a), end + 0.22 - 0.02 * k, z + 0.195 + 0.035 * math.sin(a)), (0.05 * math.cos(a), end - 0.10 - 0.05 * (k % 3), z + 0.17 + 0.04 * math.sin(a)), 0.030, 4) for k in range(8) for a in [math.tau * k / 8]], 'queue'), mane))
        if 'bard' in s:
            body += [wraps(z * 0.30, z * 1.02, w * 0.98, cy, half, lo - 0.05, 0.050, rug, 4, 14, 0.03), wraps(-z * 1.04, -z * 0.42, w * 0.94, cy, half + up, lo - 0.02, 0.050, rug, 4, 14, 0.03)]
            for k in range(3): # écailles de la croupe et du garrot
                body.append(wraps(z * (0.40 + 0.19 * k), z * (0.62 + 0.19 * k), w * 0.98, cy, half, hi - 0.20 - 0.02 * k, 0.075 - 0.004 * k, plate, 2, 12))
            body.append(wraps(-z * 0.98, -z * 0.60, w * 0.94, cy, half + up, hi - 0.22, 0.070, plate, 2, 12))
            body.append(paint(fuse([ball((0, lo + d * 0.45, -z * 1.02), (w * 0.80, d * 0.24, 0.07))], 160, 0.018, 1), plate))
        body.append(wraps(-0.33, 0.29, w * 0.98, cy, half, lo + d * 0.35, 0.020, rug, 4, 14, 0.012))
        for edge in (-0.325, 0.285):
            body.append(wraps(edge - 0.018, edge + 0.018, w * 0.98, cy, half, lo + d * 0.35, 0.026, leather, 1, 14, 0.012))
        saddle = [ball((0, hi + 0.030, 0.0), (0.17, 0.050, 0.22)), ball((0, hi + 0.075, -0.225), (0.060, 0.065, 0.030)), ball((0, hi + 0.075, 0.215), (0.155, 0.070, 0.028)), ball((0, hi + 0.045, 0.15), (0.155, 0.05, 0.09))]
        body.append(paint(fuse(saddle, 380, 0.013, 2), leather))
        body.append(wraps(-0.045, 0.045, w * 0.98, cy, half, lo + d * 0.06, 0.030, leather, 1, 14))
        for side in (-1, 1): # quartier, étrivière et étrier
            x = side * (w + 0.045)
            body.append(paint(box((x, hi - 0.17, -0.02), (0.010, 0.15, 0.10), 0.009, (0, 0, side * 0.05)), leather))
            body.append(paint(box((x + side * 0.012, (hi + lo) / 2 - 0.06, -0.055), (0.006, (hi - lo) / 2 - 0.05, 0.014), 0.003), leather))
            ring = [ball((x + side * 0.012, lo + 0.05 + 0.055 * math.sin(a), -0.055 + 0.055 * math.cos(a)), (0.020, 0.014, 0.014), detail=2) for a in [math.tau * k / 18 for k in range(18)]]
            body.append(paint(fuse(ring, 110, 0.007, 0), brass))
    part(kind + '_corps', body)

    # --- Tête, depuis l'attache du cou ---
    if rider:
        part(kind + '_tete', horse_head(s, face))
    else:
        out_, rise = s['neck']
        hw, h, l = s['head'][0] / 2, s['head'][1], s['head'][2]
        sw, sh, sl = s['snout'][0] / 2, s['snout'][1], s['snout'][2]
        mid, front = rise + h * 0.15, -out_ - l
        nose = rise - h * 0.30 + sh * 0.5
        neck_w = hw * 1.05
        fat = NECKS.get(kind, 1.0)
        shape = chain([[0, -h * 0.20, 0.10 + size * 0.03, neck_w * 1.35 * fat, h * 0.55 * fat, h * 0.40 * fat], [0, rise * 0.50, -out_ * 0.45, neck_w * 0.95 * fat ** 0.5, h * 0.44 * fat ** 0.5, h * 0.36 * fat ** 0.5], [0, mid - h * 0.02, -out_ - l * 0.12, neck_w * 0.82, h * 0.36, h * 0.32]], 5)
        shape += chain([[0, mid, -out_ - l * 0.22, hw * 0.94, h * 0.46, l * 0.34], [0, mid - h * 0.05, -out_ - l * 0.62, hw * 0.92, h * 0.42, l * 0.32], [0, mid - h * 0.16, front, sw * 1.30, sh * 0.72, l * 0.22], [0, nose + sh * 0.02, front - sl * 0.80, sw * 0.98, sh * 0.50, sl * 0.24]], 5)
        shape += [ball((side * hw * 0.55, mid + h * 0.17, -out_ - l * 0.62), (hw * 0.40, h * 0.12, l * 0.17)) for side in (-1, 1)] # arcades
        if kind == 'boar':
            shape.append(ball((0, nose, front - sl * 0.98), (sw * 1.12, sh * 0.62, sl * 0.10)))
        head = [paint(fuse(shape, 720 if kind == 'bear' else 560, max(0.008, h * 0.05), 3), face)]
        tip = front - sl * 1.02
        if kind == 'boar':
            head += [paint(ball((0, nose, tip - sl * 0.04), (sw * 0.98, sh * 0.52, sl * 0.06), detail=2), inner)] + [paint(ball((side * sw * 0.40, nose, tip - sl * 0.10), (sw * 0.18, sh * 0.20, sl * 0.02), detail=1), dark) for side in (-1, 1)]
        else:
            head.append(paint(ball((0, nose + sh * 0.24, tip + sl * 0.03), (sw * 0.48, sh * 0.24, sl * 0.10), detail=2), dark))
            head.append(paint(ball((0, nose - sh * 0.18, tip + sl * 0.22), (sw * 0.88, sh * 0.035, sl * 0.26), detail=2), dark)) # gueule
            if kind == 'fox':
                head.append(paint(fuse([ball((0, nose - sh * 0.14, front - sl * 0.34), (sw * 1.06, sh * 0.44, sl * 0.62)), ball((0, mid - h * 0.38, -out_ - l * 0.55), (hw * 0.82, h * 0.22, l * 0.42))], 160, 0.008, 1), white))
        er = max(h * 0.082, 0.014)
        for side in (-1, 1):
            ex, ey, ez = side * hw * 0.86, mid + h * 0.08, -out_ - l * 0.70
            if kind not in ('rabbit', 'deer'): # regard de chasseur, plus de face
                ex, ez = side * hw * 0.60, -out_ - l * 0.88
                ey = mid + h * 0.09
            head.append(paint(ball((ex, ey, ez), (er, er, er * 1.1), detail=2), amber if s['extra'] == 'brush' else dark))
            way = (side * 0.75, 0.25, -0.62) if kind in ('rabbit', 'deer') else (side * 0.42, 0.12, -0.90)
            if s['extra'] == 'brush':
                head.append(paint(ball(tuple(p + q * er * 0.72 for p, q in zip((ex, ey, ez), way)), (er * 0.48,) * 3, detail=1), dark))
            head.append(paint(ball(tuple(p + q * er * 0.95 for p, q in zip((ex, ey + er * 0.35, ez), way)), (er * 0.24,) * 3, detail=1), glint))
            top = (side * hw * 0.62, mid + h * 0.36, -out_ - l * 0.22)
            if kind == 'rabbit':
                head += ear(top, 0.23, 0.044, side * 0.22, face, 0.30)
            elif kind == 'deer':
                head += ear((side * hw * 0.85, mid + h * 0.24, -out_ - l * 0.12), 0.17, 0.045, side * 1.05, face)
                stem = chain([[side * 0.045, mid + h * 0.38, -out_ - l * 0.25, 0.024, 0.024, 0.024], [side * 0.14, mid + h * 0.38 + 0.18, -out_ + 0.02, 0.018, 0.018, 0.018], [side * 0.25, mid + h * 0.38 + 0.34, -out_ + 0.01, 0.015, 0.015, 0.015], [side * 0.27, mid + h * 0.38 + 0.50, -out_ - 0.07, 0.008, 0.008, 0.008]], 9)
                y0 = mid + h * 0.38
                for a, b in (((0.09, 0.09, -0.02), (0.10, 0.20, -0.17)), ((0.15, 0.19, 0.02), (0.13, 0.33, -0.12)), ((0.23, 0.31, 0.01), (0.34, 0.44, 0.06))):
                    stem += chain([[side * a[0], y0 + a[1], -out_ + a[2], 0.015, 0.015, 0.015], [side * b[0], y0 + b[1], -out_ + b[2], 0.006, 0.006, 0.006]], 8)
                head.append(paint(fuse(stem, 260, 0.007, 1), bone))
            elif kind == 'boar':
                head += ear(top, 0.13, 0.050, side * 0.45, face, 0.15)
                tusk = chain([[side * sw * 0.86, nose - sh * 0.30, front - sl * 0.55, 0.020, 0.020, 0.020], [side * sw * 1.36, nose - sh * 0.05, front - sl * 0.72, 0.016, 0.016, 0.016], [side * sw * 1.42, nose + sh * 0.62, front - sl * 0.70, 0.005, 0.005, 0.005]], 6)
                head.append(paint(fuse(tusk, 70, 0.006, 1), white))
            elif s['extra'] == 'brush':
                head += ear(top, 0.15 if kind == 'wolf' else 0.16, 0.058, side * 0.22, face, 0.05)
                cheek = [spike((side * hw * 0.80, mid - h * 0.10 - 0.02 * k, -out_ - l * 0.30), (side * hw * (1.35 - 0.08 * k), mid - h * 0.32 - 0.03 * k, -out_ + l * 0.10), hw * 0.20, 4) for k in range(4)]
                head.append(paint(join(cheek, 'joues'), white if kind == 'fox' else face))
            elif kind == 'bear':
                head.append(paint(fuse([ball((side * hw * 0.70, mid + h * 0.44, -out_ - l * 0.18), (0.080, 0.082, 0.042))], 90, 0.016, 1), face))
                head.append(paint(ball((side * hw * 0.70, mid + h * 0.44, -out_ - l * 0.18 - 0.032), (0.048, 0.050, 0.020), detail=2), inner))
            else:
                head += ear((side * hw * 0.58, mid + h * 0.38, -out_ - l * 0.16), 0.15, 0.040, side * 0.12, face, -0.10)
        if kind == 'wolf': # collerette
            ruff = [spike((neck_w * 1.05 * math.cos(a), rise * 0.35 + h * 0.46 * math.sin(a), -out_ * 0.45), (neck_w * (1.30 + 0.12 * (int(a * 9) % 2)) * math.cos(a), rise * 0.15 + h * (0.56 + 0.05 * (int(a * 9) % 2)) * math.sin(a), out_ * 0.9), hw * 0.17, 4) for a in [math.tau * k / 30 for k in range(30)]]
            head.append(paint(join(ruff, 'collerette'), face))
        if kind == 'boar':
            head.append(paint(join([spike((0, mid + h * 0.40 - 0.02 * k, -out_ - l * 0.35 + 0.045 * k), (0, mid + h * 0.40 + 0.09, -out_ - l * 0.35 + 0.045 * k + 0.07), 0.024, 3) for k in range(6)], 'toupet'), bristle))
        part(kind + '_tete', head)

    # --- Pattes en trois pièces : haut (depuis l'épaule ou la hanche), bas (depuis le genou
    # ou le jarret) et pied (depuis le sol). Droites : c'est le jeu qui les plie. ---
    t, down = s['thick'] / 2, lo + 0.06
    for name, joints in (('avant', HORSE_FORE if rider else FORELEG), ('arriere', HORSE_HIND if rider else HINDLEG)):
        fine = 0.72 if kind == 'deer' else 1.0
        full = down * LEG_SLACK[name]
        knee = full * LEG_KNEE[name]
        foot = full - knee # du genou au sol
        wide = lambda a, c: t * c * (1 if a < 0.4 else fine + (1 - fine) * 0.5)
        deep = lambda a, e: t * e * (1 if a < 0.4 else fine + (1 - fine) * 0.4)
        rows = [[0, -full * a, 0, wide(a, c), down * 0.06 + t * 0.2, deep(a, e)] for a, b, c, e in joints]
        at = next(k for k, r in enumerate(rows) if -r[1] > knee)
        f = (knee + rows[at - 1][1]) / (rows[at - 1][1] - rows[at][1])
        joint = [0, -knee, 0] + [rows[at - 1][k] + (rows[at][k] - rows[at - 1][k]) * f for k in (3, 4, 5)]
        joint[3] *= 1.12; joint[5] *= 1.12 # l'articulation, un peu plus grosse : les deux pièces s'y recouvrent
        lower = lambda r: [r[0], r[1] + knee, r[2], r[3], r[4], r[5]]
        tris = 130 if rider or kind == 'bear' else 100
        voxel = max(0.006, t * 0.17)
        part(kind + '_' + name, [paint(fuse(chain(rows[:at] + [joint], 4), tris, voxel, 2), limb)])
        shin = [paint(fuse(chain([lower(joint)] + [lower(r) for r in rows[at:]], 4), tris, voxel, 2), limb)]
        if kind == 'fox' or kind in ('horse', 'pony'):
            shin.append(paint(fuse(chain([[r[0], r[1] + knee, r[2], r[3] * 1.08, r[4], r[5] * 1.08] for r, j in zip(rows, joints) if j[0] >= (0.62 if rider else 0.60)], 4), 90, voxel, 1), sock if kind != 'pony' else white))
        part(kind + '_' + name + '_bas', shin)
        if kind in HOOVED:
            hoof = [[0, t * 1.02, t * 1.25, 0, -t * 0.30], [min(0.075, down * 0.2), t * 0.80, t * 0.92, 0, -t * 0.04]]
            sole = [paint(loft(hoof, 12), horn)]
            if kind in ('deer', 'boar'):
                sole.append(paint(box((0, down * 0.035, -t * 1.0), (t * 0.10, down * 0.035, t * 0.70), 0), dark))
        else:
            paw = [ball((0, t * 0.55, -t * 0.55), (t * 1.05, t * 0.55, t * 1.35))] + [ball((x * t, t * 0.42, -t * 1.55), (t * 0.36, t * 0.40, t * 0.52), detail=2) for x in (-0.66, 0.0, 0.66)]
            sole = [paint(fuse(paw, 120, voxel, 1), sock if kind == 'fox' else limb)]
            sole.append(paint(join([spike((x * t, t * 0.40, -t * 1.90), (x * t, t * 0.12, -t * (2.6 if kind == 'bear' else 2.25)), t * 0.13, 4) for x in (-0.66, 0.0, 0.66)], 'griffes'), dark))
        part(kind + '_' + name + '_pied', sole)

total = 0
for ob in beasts:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
unwrap(beasts)
bake(beasts, 2048, OUT + '/betes.png', 12)
export(beasts, OUT + '/betes.glb')
