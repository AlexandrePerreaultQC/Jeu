"""Le lieu du Dragon de brume (src/view/dragon_site_view.gd) : statues des trois échos, stèle,
porte de glace, nid, œuf. python sommet.py <dossier>. Sa lame de givre ne sert plus : celle du jeu
vient de tools/concepts/ia/butin/reliques.py.
Cotes du jeu : y en haut, -z devant (les statues et la stèle regardent vers -z), mètres."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *

OUT = os.path.abspath(sys.argv[1])
clear()
random.seed(23)
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
stone = matter('pierre_statue', C(84, 88, 96), C(150, 156, 166), 7, fine=46, grain=0.55, ao=1.9)
slab = matter('pierre_socle', C(62, 66, 74), C(112, 118, 128), 6, fine=46, grain=0.6, ao=1.8)
ice = matter('glace', C(120, 176, 208), C(214, 238, 250), 5, (1, 1, 0.3), fine=30, grain=0.3, ao=1.3)
glow = matter('lueur_givre', C(140, 220, 255), C(222, 250, 255), 20, ao=0.1)
wood = matter('branche', C(46, 36, 30), C(96, 78, 62), 14, (4, 4, 0.5), grain=0.5, ao=1.6)
bone = matter('os', C(160, 150, 124), C(226, 218, 192), 16, grain=0.4, ao=1.5)
dirt = matter('terre_gel', C(70, 72, 78), C(132, 138, 146), 10, grain=0.55, ao=1.5)
shell = matter('coquille', C(60, 86, 108), C(150, 184, 204), 9, fine=44, grain=0.5, ao=1.6)
dark = matter('noir', C(10, 12, 18), C(26, 30, 40), 20)
steel = matter('metal_givre', C(140, 190, 220), C(226, 244, 252), 14, (1, 1, 0.25), fine=90, grain=0.35, ao=1.0)
iron = matter('metal_noir', C(40, 42, 54), C(84, 88, 104), 12, grain=0.45, ao=1.6)
grip = matter('cuir', C(34, 30, 34), C(72, 62, 64), 30, grain=0.4, ao=1.5)
things = []
PLINTH = 0.9


def part(name, pieces, angle=50):
    ob = join(pieces, name)
    soft(ob, angle)
    things.append(ob)


def statue(name, shapes, extras=()):
    """Une bête assise sur son socle ; shapes : boules en cotes de la bête (pieds à y = 0)."""
    for ob in shapes + list(extras):
        ob.data.transform(Matrix.Translation(vec((0, PLINTH, 0))))
    base = [paint(box((0, PLINTH * 0.5, 0), (0.62, PLINTH * 0.5, 0.62), 0.05), slab), paint(box((0, PLINTH - 0.06, 0), (0.70, 0.06, 0.70), 0.03), slab),
            paint(box((0, 0.07, 0), (0.72, 0.07, 0.72), 0.03), slab)]
    part('statue_' + name, base + [paint(fuse(shapes, 900, 0.03, 2), stone)] + [paint(ob, stone) for ob in extras])


def seated(chest, bulk):
    """Corps assis : croupe au sol, poitrail dressé, deux pattes avant droites."""
    out = chain([[0, 0.30, 0.22, 0.30 * bulk, 0.30, 0.36 * bulk], [0, 0.62, 0.05, 0.26 * bulk, 0.30, 0.28 * bulk], [0, chest, -0.10, 0.23 * bulk, 0.24, 0.22 * bulk]], 4)
    out += [ball((s * 0.24 * bulk, 0.20, 0.05), (0.13, 0.20, 0.26)) for s in (-1, 1)]
    for s in (-1, 1):
        out += chain([[s * 0.13 * bulk, chest - 0.12, -0.20, 0.085, 0.10, 0.085], [s * 0.13 * bulk, 0.10, -0.26, 0.07, 0.10, 0.07]], 5) + [ball((s * 0.13 * bulk, 0.06, -0.32), (0.08, 0.06, 0.12))]
    return out


# Renard : grandes oreilles, museau fin, queue touffue enroulée devant ses pattes.
fox = seated(0.92, 0.9) + [ball((0, 1.20, -0.16), (0.19, 0.17, 0.20)), ball((0, 1.14, -0.36), (0.10, 0.085, 0.16)), ball((0, 1.11, -0.52), (0.055, 0.05, 0.08))]
fox += [ball((s * 0.17, 1.14, -0.14), (0.10, 0.10, 0.10)) for s in (-1, 1)]
fox += chain([[0.10, 0.20, 0.50, 0.15, 0.15, 0.15], [0.46, 0.20, 0.30, 0.21, 0.20, 0.21], [0.52, 0.20, -0.12, 0.19, 0.18, 0.19], [0.30, 0.18, -0.46, 0.12, 0.12, 0.12], [0.10, 0.15, -0.56, 0.05, 0.05, 0.05]], 5)
statue('renard', fox, [spike((s * 0.13, 1.30, -0.10), (s * 0.21, 1.66, -0.08), 0.085, 4) for s in (-1, 1)])
# Corbeau : perché, gros bec droit, ailes repliées, queue en éventail vers le bas.
raven = chain([[0, 0.34, 0.22, 0.26, 0.26, 0.30], [0, 0.66, 0.06, 0.30, 0.30, 0.30], [0, 0.96, -0.08, 0.22, 0.20, 0.22]], 4) + [ball((0, 1.18, -0.14), (0.185, 0.18, 0.21))]
raven += chain([[0, 1.17, -0.30, 0.085, 0.085, 0.10], [0, 1.12, -0.52, 0.06, 0.065, 0.08], [0, 1.05, -0.72, 0.022, 0.026, 0.04]], 6)
raven += [ball((s * 0.27, 0.62, 0.16), (0.09, 0.34, 0.34), (0.5, 0, s * 0.12)) for s in (-1, 1)]
raven += [ball((0.0, 0.16, 0.52), (0.20, 0.05, 0.30), (-0.55, 0, 0))] + [ball((s * 0.11, 0.10, -0.02), (0.05, 0.12, 0.05)) for s in (-1, 1)] + [ball((s * 0.11, 0.03, -0.10), (0.07, 0.035, 0.13)) for s in (-1, 1)]
statue('corbeau', raven)
# Loup : il hurle, la gueule levée vers le ciel, les oreilles couchées.
wolf = seated(1.02, 1.12) + chain([[0, 1.10, -0.14, 0.20, 0.20, 0.20], [0, 1.36, -0.20, 0.17, 0.17, 0.18], [0, 1.58, -0.24, 0.165, 0.17, 0.17]], 4)
wolf += chain([[0, 1.70, -0.30, 0.11, 0.12, 0.11], [0, 1.90, -0.38, 0.075, 0.09, 0.075], [0, 2.04, -0.43, 0.05, 0.05, 0.05]], 5)
wolf += [ball((0, 1.72, -0.40, ), (0.07, 0.11, 0.05))] + chain([[0.05, 0.14, 0.50, 0.12, 0.11, 0.12], [0.18, 0.11, 0.86, 0.10, 0.09, 0.12], [0.30, 0.08, 1.12, 0.04, 0.04, 0.06]], 5)
statue('loup', wolf, [spike((s * 0.12, 1.62, -0.12), (s * 0.20, 1.68, 0.16), 0.075, 4) for s in (-1, 1)])

# Stèle : trois tablettes où la vue pose les trois bêtes dans l'ordre, marquées d'un, deux, trois points.
rock = [box((0, 1.25, 0.05), (1.62, 1.25, 0.24), 0.08), ball((0, 2.50, 0.05), (1.50, 0.38, 0.26)), box((0, 0.12, 0.0), (1.85, 0.12, 0.45), 0.05)]
stele = [paint(fuse(rock, 700, 0.045, 2), slab)]
for k in range(3):
    x = (k - 1) * 1.02
    stele.append(paint(box((x, 0.92, -0.34), (0.36, 0.05, 0.20), 0.02), stone))
    stele.append(paint(box((x, 1.42, -0.20), (0.40, 0.52, 0.03), 0.02), dark))
    stele += [paint(ball((-x + (j - k * 0.5) * 0.17, 2.18, -0.22), (0.055, 0.055, 0.03), detail=2), glow) for j in range(k + 1)]
part('stele', stele)
part('cristal_echo', [paint(join([spike((0, 0, 0), (0, 0.42, 0), 0.15, 6), spike((0, 0, 0), (0, -0.30, 0), 0.15, 6)], 'cristal'), glow)], 20)

# Porte de glace : un buisson de lames gelées, que la vue répète en travers du sentier.
ROOT = 5.0  # profondeur des racines (m)
shards = []
for k in range(11):
    a = math.tau * k / 11 + random.random()
    r = 0.25 + 1.35 * random.random()
    x, z = math.cos(a) * r * 1.25, math.sin(a) * r * 0.6
    width = 0.42 + 0.35 * random.random()
    shards.append(spike((x, -0.3, z), (x * 1.5 + random.uniform(-0.3, 0.3), 2.6 + 3.2 * (1.0 - r / 1.7) + random.random(), z * 1.6), width, 6))
    # Sa racine : la lame continue sous terre, pour ne jamais flotter au-dessus d'une pente.
    shards.append(spike((x, -0.3, z), (x * 0.85, -ROOT, z * 0.85), width, 6))
part('porte_givre', [paint(join(shards, 'lames'), ice)], 25)
part('glacon', [paint(spike((0, 1.7, 0), (0, 0, 0), 0.30, 6), ice)], 25)

# Nid : couronne de branches noircies et d'os autour d'un creux de terre gelée.
twigs, bones = [], []
for k in range(34):
    a = math.tau * k / 34 + random.uniform(-0.1, 0.1)
    r = 1.75 + random.uniform(-0.25, 0.3)
    p = (math.cos(a) * r, 0.12 + 0.42 * random.random(), math.sin(a) * r)
    q = (math.cos(a + 0.85) * (r + random.uniform(-0.3, 0.4)), 0.15 + 0.55 * random.random(), math.sin(a + 0.85) * (r + random.uniform(-0.3, 0.4)))
    (bones if k % 6 == 3 else twigs).append(spike(p, q, 0.10 if k % 6 != 3 else 0.065, 5))
part('nid', [paint(fuse([ball((0, 0.02, 0), (2.25, 0.24, 2.25))], 300, 0.06, 1), dirt), paint(join(twigs, 'branches'), wood), paint(join(bones, 'os'), bone)], 40)

# Œuf : écailles sombres, veines de givre qui luisent. Brisé : il n'en reste que le fond.
def veins(top):
    out = []
    for k in range(7):
        a = math.tau * k / 7 + 0.3
        pts = [(math.cos(a + 0.25 * math.sin(j * 1.7 + k)) * rr, y, math.sin(a + 0.25 * math.sin(j * 1.7 + k)) * rr)
               for j in range(6) for y in [0.12 + (top - 0.12) * j / 5] for rr in [0.585 * math.sqrt(max(1.0 - ((y - 0.80) / 0.80) ** 2, 0.02))]]
        out += [spike(a_, b_, 0.022, 4) for a_, b_ in zip(pts, pts[1:])]
    return paint(join(out, 'veines'), glow)


part('oeuf', [paint(fuse([ball((0, 0.80, 0), (0.56, 0.80, 0.56))], 420, 0.03, 2), shell), veins(1.45)])
def bowl(seg=18):
    """Le fond de la coquille, creux, au bord déchiqueté."""
    rim = [0.58 + 0.30 * random.random() * (k % 2) + 0.08 * random.random() for k in range(seg)]
    rows = [(0.02, 0.20), (0.20, 0.42), (0.45, 0.54), (None, 0.56), (None, 0.50), (0.42, 0.44), (0.30, 0.22)]
    verts = [(math.cos(math.tau * k / seg) * r, rim[k] if y is None else y, math.sin(math.tau * k / seg) * r) for y, r in rows for k in range(seg)]
    faces = [(a * seg + k, a * seg + (k + 1) % seg, (a + 1) * seg + (k + 1) % seg, (a + 1) * seg + k) for a in range(len(rows) - 1) for k in range(seg)]
    faces += [tuple(range(seg)), tuple((len(rows) - 1) * seg + k for k in range(seg))]
    return mesh('fond', verts, faces)


broken = bowl()
part('oeuf_brise', [paint(broken, shell), veins(0.5)]
     + [paint(box((0.9 * math.cos(a), 0.05, 0.9 * math.sin(a)), (0.22, 0.02, 0.16), 0.01, (0.2, a, 0.1)), shell) for a in (0.4, 2.3, 4.4)], 35)

# Lame de givre : droite, pâle, hérissée de cristaux sur un tranchant ; debout, puis couchée vers -z.
def blade(low, high, wide, thick):
    verts, faces = [], []
    rows = [(low, 1.0), (low + 0.03, 0.96), (low + (high - low) * 0.62, 0.86), (high - 0.16, 0.66), (high - 0.06, 0.38)]
    for y, w in rows:
        verts += [(-wide * w, y, 0), (-wide * 0.30 * w, y, thick), (wide * 0.30 * w, y, thick), (wide * w, y, 0), (wide * 0.30 * w, y, -thick), (-wide * 0.30 * w, y, -thick)]
    n = len(rows)
    for k in range(n - 1):
        for j in range(6):
            l = (j + 1) % 6
            faces.append((k * 6 + j, k * 6 + l, k * 6 + 6 + l, k * 6 + 6 + j))
    verts.append((0, high, 0))
    faces += [((n - 1) * 6 + j, (n - 1) * 6 + (j + 1) % 6, n * 6) for j in range(6)]
    return mesh('lame', verts, faces)


sword = [paint(blade(0.13, 1.36, 0.066, 0.012), steel)]
sword += [paint(spike((0.04, 0.30 + 0.17 * k, 0), (0.115 + 0.02 * (k % 2), 0.42 + 0.17 * k, 0), 0.022, 4), glow) for k in range(5)]
guard = [ball((0, 0.105, 0), (0.05, 0.03, 0.03))]
for s in (-1, 1): # garde en ailes déployées
    guard += chain([[s * 0.03, 0.105, 0, 0.022, 0.022, 0.020], [s * 0.13, 0.135, 0, 0.018, 0.026, 0.014], [s * 0.20, 0.075, 0, 0.008, 0.012, 0.008]], 6)
    guard += [ball((s * 0.10, 0.085, 0), (0.05, 0.035, 0.008), (0, 0, s * 0.5))]
sword.append(paint(fuse(guard, 420, 0.005, 1), iron))
sword.append(paint(loft([[-0.22, 0.019, 0.017, 0, 0], [-0.10, 0.023, 0.020, 0, 0], [0.09, 0.019, 0.018, 0, 0]], 12), grip))
sword.append(paint(join([spike((0, -0.215, 0), (0, -0.33, 0), 0.034, 6), spike((0, -0.225, 0), (0, -0.19, 0), 0.034, 6)], 'pommeau'), glow))
lame = join(sword, 'lame_givre')
lame.data.transform(Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))))
soft(lame, 32)
things.append(lame)

total = 0
for ob in things:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
unwrap(things)
bake(things, 1024, OUT + '/sommet.png', 12)
export(things, OUT + '/sommet.glb')
