"""Le Dragon de brume (src/view/dragon_view.gd) : une vouivre sombre aux épines de givre, deux
pattes, deux grandes ailes sur lesquelles elle s'appuie. python dragon.py <dossier>
Une pièce par os, dans le repère de son articulation (y en haut, -z devant, mètres). Les
articulations sont dans SHAPE de dragon_view.gd : garder les mêmes cotes des deux côtés."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *

OUT = os.path.abspath(sys.argv[1])
clear()
random.seed(11)
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
scale_ = matter('ecaille_dragon', C(30, 34, 44), C(78, 88, 104), 5, fine=38, grain=0.55, ao=2.0)
back = matter('ecaille_dos', C(22, 24, 32), C(54, 60, 74), 6, fine=38, grain=0.55, ao=1.8)
belly = matter('ventre_dragon', C(96, 108, 122), C(160, 172, 184), 7, (1, 1, 4), fine=40, grain=0.45, ao=1.7)
skin = matter('membrane', C(28, 32, 44), C(74, 82, 102), 3, (1, 3, 1), fine=24, grain=0.4, ao=1.2)
frost = matter('corne_givre', C(150, 176, 196), C(232, 242, 248), 9, fine=50, grain=0.4, ao=1.5)
gum = matter('gueule', C(52, 20, 34), C(96, 40, 56), 12)
glow = matter('lueur_givre', C(140, 220, 255), C(222, 250, 255), 20, ao=0.1)
dark = matter('noir', C(12, 12, 18), C(30, 30, 40), 20)
parts = []

NECK = 1.0   # longueur d'un tronçon de cou
TAIL = 1.1   # longueur d'un tronçon de queue
ELBOW = (1.6, 0.25, 0.35)
WRIST = (3.3, 0.10, -0.5)        # poignet, depuis l'épaule
FINGERS = [(4.4, 0.0, 0.3), (3.6, -0.10, 2.6), (1.6, -0.15, 3.6), (0.0, -0.20, 3.3)] # bouts, depuis le poignet
FLANK = [(0.05, -0.25, 0.5), (0.15, -0.45, 2.7)] # attache de la membrane le long du corps


def part(name, pieces, angle=55):
    ob = join(pieces, name)
    soft(ob, angle)
    parts.append(ob)


def along(line, t):
    """Point d'une ligne brisée, t de 0 à 1."""
    f = min(max(t, 0.0), 1.0) * (len(line) - 1)
    k = min(int(f), len(line) - 2)
    return mix(line[k], line[k + 1], f - k)


def membrane(lead, trail, rows, cols, sag, scallop, across):
    """Peau tendue entre deux lignes d'os. across : le bord libre est au bout des os (vrai) ou
    le long de « trail » (faux) ; il se creuse en feston."""
    verts, faces = [], []
    for i in range(rows + 1):
        for j in range(cols + 1):
            t, u = 0.05 + 0.95 * i / rows, j / cols
            if across:
                t *= 1.0 - scallop * math.sin(math.pi * u)
            else:
                u *= 1.0 - scallop * math.sin(math.pi * t)
            p = mix(along(lead, t), along(trail, t), u)
            p[1] -= sag * math.sin(math.pi * u) * t
            verts.append(tuple(p))
    for i in range(rows):
        for j in range(cols):
            a = i * (cols + 1) + j
            faces.append((a, a + 1, a + cols + 2, a + cols + 1))
    ob = mesh('membrane', verts, faces)
    apply(ob, 'SOLIDIFY', thickness=0.05, offset=0.0)
    return paint(ob, skin)


def bone_line(points, r0, r1, steps=7):
    """Un os : boules de r0 à r1 le long d'une ligne brisée."""
    n = len(points) - 1
    return chain([[*p, r, r, r] for k, p in enumerate(points) for r in [r0 + (r1 - r0) * k / n]], steps)


def ridge(points, height, r, lean=0.35):
    """Épines de givre plantées le long du dos : [x, y, z] de leurs pieds."""
    return [paint(spike((x, y - r, z), (x, y + height * (0.75 + 0.5 * random.random()), z + height * lean), r, 5), frost) for x, y, z in points]


# --- Le tronc : poitrail profond, épaules hautes, bassin étroit ---
trunk = [ball((0, 2.25, -0.9), (0.86, 0.84, 1.05)), ball((0, 2.12, 0.2), (0.74, 0.70, 1.15)), ball((0, 2.02, 1.25), (0.66, 0.60, 0.95)),
         ball((0, 2.62, -1.65), (0.50, 0.52, 0.70)), ball((0, 2.02, 2.05), (0.46, 0.44, 0.65)), ball((0, 1.80, -0.75), (0.62, 0.50, 0.85))]
trunk += [ball((s * 0.62, 2.62, -1.05), (0.42, 0.40, 0.62)) for s in (-1, 1)] + [ball((s * 0.52, 2.05, 1.15), (0.36, 0.46, 0.52)) for s in (-1, 1)]
body = [paint(fuse(trunk, 2600, 0.055, 3), scale_)]
plates = [ball((0, 1.42 + 0.035 * k + (0.16 if k > 5 else 0.0) * (k - 5) * 0.4, -1.45 + 0.42 * k), (0.40 - 0.022 * k, 0.11, 0.25)) for k in range(9)]
body.append(paint(fuse(plates, 520, 0.04, 1), belly))
body += ridge([(0, 2.98 - 0.02 * k - 0.016 * k * k * 0.5, -1.7 + 0.42 * k) for k in range(10)], 0.46, 0.085)
for s in (-1, 1): # rangs d'écailles dressées sur les flancs du dos
    body += [paint(ball((s * (0.42 - 0.012 * k), 2.82 - 0.05 * k, -1.2 + 0.36 * k), (0.11, 0.05, 0.17), (0.25, 0, s * 0.6), detail=2), back) for k in range(9)]
part('dragon_corps', body)

# --- Cou et queue : un tronçon chacun, que la vue enchaîne en le rapetissant ---
neck = bone_line([(0, 0, 0.08), (0, 0.0, -NECK * 0.5), (0, 0, -NECK - 0.08)], 0.44, 0.40, 6)
part('dragon_cou', [paint(fuse(neck, 420, 0.045, 2), scale_), paint(fuse([ball((0, -0.33, -NECK * f), (0.26, 0.10, 0.24)) for f in (0.25, 0.75)], 120, 0.04, 1), belly)]
     + ridge([(0, 0.40, -NECK * f) for f in (0.2, 0.7)], 0.36, 0.07, -0.3))
tail = bone_line([(0, 0, -0.08), (0, 0, TAIL * 0.5), (0, 0, TAIL + 0.08)], 0.42, 0.35, 6)
part('dragon_queue', [paint(fuse(tail, 360, 0.045, 2), scale_)] + ridge([(0, 0.36, TAIL * f) for f in (0.3, 0.8)], 0.30, 0.06))
tip = bone_line([(0, 0, -0.05), (0, 0, 0.5), (0, 0.02, 1.0)], 0.36, 0.10, 6)
blades = [paint(spike((0, 0, 0.45 + 0.22 * k), (s * (0.62 - 0.10 * k), 0.10, 0.95 + 0.32 * k), 0.10, 4), frost) for k in range(3) for s in (-1, 1)]
part('dragon_queue_bout', [paint(fuse(tip, 260, 0.04, 2), scale_), paint(spike((0, 0, 0.9), (0, 0.05, 1.9), 0.11, 5), frost)] + blades)

# --- La tête : crâne plat, museau long, couronne de cornes pâles couchées vers l'arrière ---
skull = [ball((0, 0.04, -0.32), (0.37, 0.30, 0.46)), ball((0, -0.02, -0.80), (0.27, 0.20, 0.40)), ball((0, -0.03, -1.22), (0.20, 0.15, 0.30)),
         ball((0, 0.02, -1.44), (0.17, 0.13, 0.15)), ball((0, 0.06, 0.05), (0.33, 0.28, 0.30))]
skull += [ball((s * 0.24, 0.20, -0.52), (0.14, 0.09, 0.26), (0, s * 0.25, 0)) for s in (-1, 1)] + [ball((s * 0.10, 0.07, -1.47), (0.06, 0.06, 0.08)) for s in (-1, 1)]
skull += [ball((s * 0.33, -0.08, -0.25), (0.14, 0.17, 0.26)) for s in (-1, 1)]
head = [paint(fuse(skull, 1500, 0.03, 2), scale_)]
for s in (-1, 1):
    head.append(paint(fuse(bone_line([(s * 0.22, 0.24, 0.0), (s * 0.34, 0.48, 0.55), (s * 0.40, 0.56, 1.15), (s * 0.36, 0.50, 1.60)], 0.115, 0.02, 8), 300, 0.022, 1), frost))
    head.append(paint(fuse(bone_line([(s * 0.36, 0.02, 0.05), (s * 0.56, 0.10, 0.50), (s * 0.60, 0.08, 0.95)], 0.085, 0.015, 8), 180, 0.02, 1), frost))
    head.append(paint(spike((s * 0.36, -0.16, -0.10), (s * 0.52, -0.26, 0.38), 0.06, 5), frost))
    head.append(paint(ball((s * 0.275, 0.115, -0.60), (0.045, 0.05, 0.085), (0, s * 0.3, 0), detail=2), glow))
    head.append(paint(ball((s * 0.305, 0.115, -0.615), (0.014, 0.045, 0.03), (0, s * 0.3, 0), detail=1), dark))
    head.append(paint(ball((s * 0.095, 0.085, -1.555), (0.022, 0.016, 0.03), detail=1), dark))
    head += [paint(spike((s * (0.24 - 0.085 * f), -0.12, -0.72 - 0.70 * f), (s * (0.24 - 0.085 * f), -0.30 + 0.07 * f, -0.74 - 0.70 * f), 0.032, 4), frost) for f in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
head += ridge([(0, 0.30, -0.25), (0, 0.33, 0.12)], 0.30, 0.06)
head.append(paint(ball((0, -0.13, -0.75), (0.20, 0.03, 0.62), detail=2), gum))
part('dragon_tete', head)
jaw = [ball((0, -0.04, -0.05), (0.27, 0.12, 0.22)), ball((0, -0.06, -0.55), (0.20, 0.09, 0.36)), ball((0, -0.05, -1.05), (0.14, 0.075, 0.22))]
jaw += [ball((s * 0.24, 0.06, 0.02), (0.09, 0.15, 0.14)) for s in (-1, 1)]
mouth = [paint(fuse(jaw, 520, 0.028, 2), scale_), paint(ball((0, 0.03, -0.55), (0.16, 0.025, 0.50), detail=2), gum), paint(ball((0, 0.06, -0.02), (0.13, 0.10, 0.10), detail=2), glow)]
mouth += [paint(spike((s * (0.17 - 0.06 * f), 0.0, -0.45 - 0.68 * f), (s * (0.17 - 0.06 * f), 0.15 - 0.05 * f, -0.47 - 0.68 * f), 0.028, 4), frost) for s in (-1, 1) for f in (0.0, 0.25, 0.5, 0.75, 1.0)]
mouth += [paint(spike((0, -0.10, -0.40 - 0.25 * k), (0, -0.26, -0.30 - 0.25 * k), 0.04, 4), frost) for k in range(2)]
part('dragon_machoire', mouth)

# --- Ailes : bras (épaule -> poignet) et main (trois doigts), une paire par côté ---
for s, side in ((1, 'd'), (-1, 'g')):
    flip = lambda p: (p[0] * s, p[1], p[2])
    arm_line = [(0, 0, 0), flip(ELBOW), flip(WRIST)]
    back_edge = [flip(FLANK[0]), flip(FLANK[1]), flip((WRIST[0] + FINGERS[3][0], WRIST[1] + FINGERS[3][1], WRIST[2] + FINGERS[3][2]))]
    arm = [paint(fuse(bone_line(arm_line, 0.20, 0.11, 9) + [ball((0, 0, 0), (0.30, 0.28, 0.34)), ball(flip(ELBOW), (0.17, 0.17, 0.17))], 560, 0.04, 2), scale_),
           membrane(arm_line, back_edge, 8, 7, 0.22, 0.16, False),
           paint(spike(flip(ELBOW), flip((ELBOW[0] + 0.15, ELBOW[1] + 0.1, ELBOW[2] + 0.75)), 0.07, 5), frost)]
    part('dragon_aile_' + side, arm)
    hand = [paint(ball((0, 0, 0), (0.16, 0.15, 0.16)), scale_)]
    for k, tip_ in enumerate(FINGERS):
        mid = mix((0, 0, 0), tip_, 0.5)
        mid[1] += 0.12
        hand.append(paint(fuse(bone_line([(0, 0, 0), flip(mid), flip(tip_)], 0.10, 0.03, 10), 220, 0.03, 1), scale_))
        if k > 0:
            hand.append(membrane([(0, 0, 0), flip(FINGERS[k - 1])], [(0, 0, 0), flip(tip_)], 7, 6, 0.18, 0.20, True))
    hand.append(paint(spike((0, 0, 0), flip((0.10, -0.05, -0.75)), 0.085, 5), frost)) # griffe du pouce : il marche dessus
    hand.append(paint(spike(flip(FINGERS[0]), flip((FINGERS[0][0] + 0.25, 0.0, FINGERS[0][2] + 0.25)), 0.04, 4), frost))
    part('dragon_main_' + side, hand)

# --- Pattes : cuisse (hanche -> genou), puis jarret et serres ---
KNEE = (0, -1.0, -0.45)
thigh = chain([[0, 0.05, 0.05, 0.36, 0.46, 0.50], [0, -0.45, -0.18, 0.31, 0.38, 0.40], [*KNEE, 0.22, 0.24, 0.26]], 6)
part('dragon_cuisse', [paint(fuse(thigh, 520, 0.04, 2), scale_)])
shin = chain([[0, 0, 0, 0.21, 0.23, 0.24], [0, -0.55, 0.28, 0.15, 0.20, 0.17], [0, -0.88, 0.30, 0.13, 0.14, 0.15], [0, -1.02, 0.05, 0.19, 0.10, 0.26]], 6)
claws = [paint(spike((x, -1.02, -0.12), (x * 1.9, -1.10, -0.62), 0.075, 5), frost) for x in (-0.14, 0.0, 0.14)] + [paint(spike((0, -1.0, 0.28), (0, -1.10, 0.60), 0.06, 5), frost)]
toes = [ball((x, -1.04, -0.18), (0.075, 0.07, 0.20)) for x in (-0.14, 0.0, 0.14)]
part('dragon_jarret', [paint(fuse(shin + toes, 520, 0.035, 2), scale_), paint(spike((0, -0.5, 0.42), (0, -0.35, 0.80), 0.06, 5), frost)] + claws)

total = 0
for ob in parts:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
unwrap(parts)
bake(parts, 2048, OUT + '/dragon.png', 10)
export(parts, OUT + '/dragon.glb')
