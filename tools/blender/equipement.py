"""Ce qui se porte par-dessus le corps : armures, casques, bottes, coiffures de métier.
python equipement.py <dossier>
Mêmes repères que corps.py : buste et tête dans celui du modèle, canon à l'épaule, jambière et
bottes au genou. Les matières de ZONES (graver.gd) sont grises : la tenue les colore."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *

OUT = os.path.abspath(sys.argv[1])
clear()
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
GREY = (C(104, 104, 104), C(152, 152, 152))
tunic = matter('tunique', *GREY, 9, weave=0.13, grain=0.35)
leather = matter('cuir', C(84, 54, 32), C(142, 96, 58), 13, grain=0.4, ao=1.4)
dark = matter('cuir_noir', C(44, 29, 21), C(82, 54, 36), 13, grain=0.4, ao=1.4)
iron = matter('metal_fer', C(104, 110, 120), C(172, 178, 186), 12, grain=0.45, ao=1.5)
rim = matter('metal_sombre', C(58, 60, 68), C(104, 106, 114), 14, grain=0.4, ao=1.4)
gold = matter('metal_or', C(158, 112, 44), C(228, 186, 100), 12, grain=0.4, ao=1.5)
bronze = matter('metal_bronze', C(86, 58, 30), C(140, 98, 50), 14, grain=0.4, ao=1.4)
straw = matter('paille', C(150, 116, 56), C(214, 178, 100), 40, (1, 6, 1), grain=0.5, ao=1.3)
linen = matter('lin', C(176, 164, 140), C(222, 212, 188), 12, weave=0.18, grain=0.35)
black = matter('noir', C(22, 18, 18), C(36, 30, 28), 20)
red = matter('rouge', C(120, 24, 20), C(176, 46, 36), 10, weave=0.13, grain=0.35)
sage = matter('vert', C(26, 66, 62), C(48, 104, 96), 10, weave=0.13, grain=0.35)
plume = matter('plume', C(190, 182, 162), C(240, 234, 218), 60, (1, 6, 1), grain=0.5)
parts = []


def part(name, pieces, angle=45):
    ob = join(pieces, name)
    soft(ob, angle)
    parts.append(ob)


def band(rings, seg=22):
    return loft(rings, seg)


def ridge(points, wide, thick, tris=90):
    """Baguette le long d'une suite de points."""
    return fuse([ball(tuple(a[i] + (b[i] - a[i]) * f / 4 for i in range(3)), (wide, wide, thick), detail=2)
                 for a, b in zip(points, points[1:]) for f in range(5)], tris, 0.007, 1)


def studs(spots, material, r=0.011):
    return paint(join([ball(p, (r, r, r), detail=1) for p in spots], 'clous'), material)


# --- Bustes ---
SHELL = [[0.925, 0.212, 0.158, 0, 0], [1.02, 0.222, 0.168, 0, -0.002], [1.17, 0.258, 0.186, 0, -0.006],
         [1.30, 0.284, 0.186, 0, 0.0], [1.40, 0.268, 0.170, 0, 0.004], [1.455, 0.198, 0.132, 0, 0.010]]
def grown(rings, g):
    return [[y, a + g, b + g, x, z] for y, a, b, x, z in rings]


def shoulder(s, main, edge, wide, lames):
    out = []
    for k in range(lames):
        y, g = 1.445 - 0.062 * k, 1.0 + 0.05 * k
        dome = fuse([ball((s * (0.325 + 0.014 * k), y - 0.045, 0), (wide * g, 0.082, 0.125 * g), (0, 0, -s * 0.30))], 150, 0.012, 1,
                    cut=box((s * 0.33, y - 0.145, 0), (0.3, 0.075, 0.3), 0, (0, 0, -s * 0.30)))
        out.append(paint(dome, main))
        hem = band([[-0.009, wide * g + 0.004, 0.125 * g + 0.004, 0, 0], [0.009, wide * g + 0.003, 0.125 * g + 0.003, 0, 0]], 18)
        hem.data.transform(Matrix.Translation(vec((s * (0.325 + 0.014 * k) - s * 0.022, y - 0.068, 0))) @ Euler((0, s * 0.30, 0)).to_matrix().to_4x4())
        out.append(paint(hem, edge))
    return out


def collar(material):
    return paint(band([[1.440, 0.165, 0.128, 0, 0.012], [1.500, 0.108, 0.100, 0, 0.012], [1.508, 0.098, 0.090, 0, 0.012]], 18), material)


def tassets(main, edge):
    out = []
    for k in range(6):
        a = math.tau * (k + 0.5) / 6
        x, z = math.sin(a), -math.cos(a)
        plate = box((0, 0, 0), (0.092, 0.092, 0.010), 0.008)
        lip = box((0, -0.092, 0), (0.094, 0.011, 0.014), 0.006)
        for ob, m in ((plate, main), (lip, edge)):
            ob.data.transform(Matrix.Translation(vec((x * 0.262, 0.800, z * 0.196))) @ Euler((0.16, 0, -math.atan2(x, -z))).to_matrix().to_4x4())
            out.append(paint(ob, m))
    return out


# 1 : cuir clouté, lacé sur les flancs.
bits = [paint(band(SHELL), leather), collar(dark)]
for y0, y1 in ((0.915, 0.955), (1.09, 1.112)):
    k = lambda y: next(([p[1] + (q[1] - p[1]) * (y - p[0]) / (q[0] - p[0]), p[2] + (q[2] - p[2]) * (y - p[0]) / (q[0] - p[0])] for p, q in zip(SHELL, SHELL[1:]) if p[0] <= y <= q[0]), [0.212, 0.158])
    a, b = k(y0), k(y1)
    bits.append(paint(band([[y0, a[0] + 0.010, a[1] + 0.010, 0, -0.003], [y1, b[0] + 0.010, b[1] + 0.010, 0, -0.003]]), dark))
bits.append(studs([(x, y, z) for x in (-0.13, -0.065, 0, 0.065, 0.13) for y, z in ((1.17, -0.180), (1.30, -0.172))] + [(x, y, 0.172) for x in (-0.12, 0, 0.12) for y in (1.17, 1.30)], rim))
for s in (-1, 1):
    bits += shoulder(s, leather, dark, 0.112, 2)
part('armure_1', bits)

# 2 : plates de fer, arête au milieu, tassettes.
for level, main, edge, wide, lames in ((2, iron, rim, 0.122, 2), (3, gold, bronze, 0.135, 3)):
    bits = [paint(band(SHELL), main), collar(edge)]
    bits.append(paint(band([[0.905, 0.226, 0.172, 0, 0], [0.955, 0.224, 0.172, 0, 0]]), edge))
    bits.append(paint(ridge([(0, 0.96, -0.166), (0, 1.17, -0.196), (0, 1.38, -0.172)], 0.011, 0.011), edge))
    for y in (1.02, 1.08): # lames du ventre
        bits.append(paint(band([[y - 0.006, 0.232, 0.177, 0, -0.003], [y + 0.006, 0.234, 0.180, 0, -0.003]]), edge))
    bits += tassets(main, edge)
    for s in (-1, 1):
        bits += shoulder(s, main, edge, wide, lames)
        bits.append(paint(ridge([(s * 0.20, 1.40, -0.128), (s * 0.12, 1.30, -0.182), (s * 0.03, 1.25, -0.196)], 0.008, 0.008), edge))
    if level == 3: # écailles d'or et pointe d'épaule : la silhouette du plus haut niveau
        for s in (-1, 1):
            bits.append(paint(ridge([(s * 0.30, 1.47, 0.01), (s * 0.36, 1.53, 0.0), (s * 0.43, 1.555, 0.0)], 0.020, 0.020), edge))
        bits.append(studs([(x * 0.05, 1.33 - abs(x) * 0.015, -0.187 + abs(x) * 0.006) for x in (-3, -2, -1, 1, 2, 3)], edge, 0.012))
    part('armure_%d' % level, bits)

# --- Casques ---
def bowl(material, tris=320, grow=1.0, low=1.655):
    return paint(fuse([ball((0, 1.665, 0.012), (0.132 * grow, 0.152 * grow, 0.150 * grow))], tris, 0.009, 1,
                      cut=box((0, low - 0.20, 0), (0.3, 0.20, 0.3), 0)), material)


def brim(y, r, z, material, h=0.022, out=0.008):
    return paint(band([[y, r + out, z + out, 0, 0.012], [y + h, r + out - 0.001, z + out - 0.001, 0, 0.012]], 24), material)


def coif(material): # nuque et joues couvertes, visage libre
    return paint(fuse([ball((0, 1.60, 0.030), (0.126, 0.150, 0.128)), loft([[1.44, 0.150, 0.125, 0, 0.014], [1.56, 0.112, 0.105, 0, 0.018]])], 380, 0.010, 2,
                      cut=ball((0, 1.605, -0.115), (0.090, 0.112, 0.120))), material)


part('casque_1', [bowl(leather), brim(1.655, 0.132, 0.150, dark), coif(dark),
                  paint(ridge([(0, 1.67, -0.142), (0, 1.79, -0.085), (0, 1.822, 0.01), (0, 1.79, 0.105), (0, 1.67, 0.166)], 0.010, 0.010), dark)])
for level, main, edge in ((2, iron, rim), (3, gold, bronze)):
    bits = [bowl(main), brim(1.650, 0.132, 0.150, edge, 0.028), coif(dark)]
    bits.append(paint(ridge([(0, 1.67, -0.142), (0, 1.79, -0.085), (0, 1.822, 0.01), (0, 1.79, 0.105), (0, 1.67, 0.166)], 0.012, 0.012), edge))
    bits.append(paint(box((0, 1.612, -0.146), (0.014, 0.050, 0.007), 0.005, (0.08, 0, 0)), main)) # nasal
    if level == 3:
        for s in (-1, 1): # joues, puis ailettes basses, à nous : ni cornes ni ailes de viking
            bits.append(paint(box((s * 0.112, 1.578, -0.045), (0.010, 0.078, 0.052), 0.009, (0, s * 0.35, 0)), main))
            bits.append(paint(box((s * 0.114, 1.505, -0.045), (0.013, 0.010, 0.054), 0.006, (0, s * 0.35, 0)), edge))
    high = 0.075 if level == 2 else 0.125 # cimier : un éventail de crin à la couleur du porteur
    fan = []
    for k in range(9):
        a = -0.75 + k * 0.24
        root = (0, 1.665 + 0.150 * math.cos(a), 0.012 + 0.148 * math.sin(a))
        tip = (0, 1.665 + (0.150 + high) * math.cos(a + 0.10), 0.012 + (0.148 + high) * math.sin(a + 0.10))
        fan.append(ridge([root, tip], 0.012, 0.024, 44))
    bits.append(paint(join(fan, 'cimier'), tunic))
    part('casque_%d' % level, bits)

# --- Canons d'avant-bras et jambières ---
for level, main, edge in ((2, iron, rim), (3, gold, bronze)):
    part('canon_%d' % level, [paint(band([[-0.470, 0.060, 0.066, 0, -0.020], [-0.38, 0.072, 0.079, 0, -0.014], [-0.285, 0.088, 0.096, 0, -0.007]], 16), main),
                              paint(band([[-0.474, 0.064, 0.070, 0, -0.020], [-0.455, 0.066, 0.072, 0, -0.020]], 16), edge),
                              paint(band([[-0.300, 0.090, 0.098, 0, -0.008], [-0.275, 0.094, 0.102, 0, -0.007]], 16), edge)])
part('jambiere_3', [paint(band([[-0.300, 0.086, 0.096, 0, 0.010], [-0.19, 0.114, 0.122, 0, 0.012], [-0.09, 0.104, 0.112, 0, 0.012]], 16), gold),
                    paint(fuse([ball((0, -0.03, -0.050), (0.082, 0.075, 0.062))], 90, 0.010, 1), gold),
                    paint(band([[-0.112, 0.110, 0.118, 0, 0.010], [-0.090, 0.108, 0.116, 0, 0.010]], 16), bronze),
                    paint(ridge([(0, -0.27, -0.090), (0, -0.19, -0.116), (0, -0.11, -0.108)], 0.009, 0.009), bronze)])

# --- Bottes : par-dessus celles du corps ---
def boot(level, main, edge, top):
    out = [paint(fuse([loft([[-0.400, 0.078, 0.088, 0, 0.010], [-0.30, 0.080, 0.088, 0, 0.012], [top, 0.104, 0.112, 0, 0.012]]),
                       ball((0, -0.368, -0.052), (0.080, 0.056, 0.138)), ball((0, -0.380, -0.128), (0.073, 0.043, 0.072))], 280, 0.012, 2), main)]
    out.append(paint(band([[top - 0.045, 0.110, 0.118, 0, 0.012], [top + 0.012, 0.114, 0.122, 0, 0.012]], 16), edge))
    out.append(paint(band([[-0.418, 0.084, 0.170, 0, -0.047], [-0.394, 0.086, 0.172, 0, -0.047]], 16), black))
    if level == 1:
        for y in (-0.25, -0.32):
            out.append(paint(band([[y - 0.010, 0.094, 0.102, 0, 0.011], [y + 0.010, 0.095, 0.103, 0, 0.011]], 14), edge))
    else: # bout ferré
        out.append(paint(fuse([ball((0, -0.378, -0.150), (0.070, 0.046, 0.062))], 90, 0.010, 1), edge))
        out.append(paint(ridge([(0, -0.31, -0.090), (0, top - 0.05, -0.104)], 0.010, 0.010), edge))
    if level == 3: # plumes à la cheville
        for s in (-1, 1):
            for k in range(3):
                out.append(paint(spike((s * 0.096, -0.31 + k * 0.032, 0.03), (s * (0.125 + 0.012 * k), -0.255 + k * 0.060, 0.165 + 0.02 * k), 0.022, 5), plume))
    part('botte_%d' % level, out)


boot(1, leather, dark, -0.150)
boot(2, iron, rim, -0.125)
boot(3, gold, bronze, -0.100)

# --- Coiffures des habitants ---
def hat(name, *pieces):
    part(name, list(pieces))


def disc(y, r, droop, material, thick=0.012, seg=26, wave=0.0):
    ob = loft([[y - droop, r, r, 0, 0.012], [y - droop + thick, r * 0.995, r * 0.995, 0, 0.012], [y, 0.13, 0.145, 0, 0.012], [y + 0.02, 0.10, 0.11, 0, 0.012]], seg, wave, 5)
    return paint(ob, material)


crown = lambda low, high, top, material: paint(loft([[low, 0.136, 0.152, 0, 0.012], [low + (high - low) * 0.6, 0.126, 0.140, 0, 0.012], [high, top, top * 1.08, 0, 0.016]], 20), material)
hat('chapeau_paille', disc(1.715, 0.335, 0.035, straw, 0.014, 26, 0.03), crown(1.695, 1.855, 0.080, straw), paint(band([[1.706, 0.141, 0.157, 0, 0.012], [1.738, 0.139, 0.155, 0, 0.012]], 20), dark))
hat('chapel', disc(1.715, 0.262, 0.045, iron, 0.012), bowl(iron, 300, 1.02, 1.69), brim(1.70, 0.134, 0.152, rim), coif(dark),
    paint(ridge([(0, 1.72, -0.140), (0, 1.80, -0.075), (0, 1.825, 0.01), (0, 1.80, 0.095), (0, 1.72, 0.160)], 0.010, 0.010), rim))
GREAT = [[1.455, 0.158, 0.165, 0, 0.0], [1.60, 0.150, 0.165, 0, 0.0], [1.76, 0.146, 0.156, 0, 0.004], [1.825, 0.112, 0.118, 0, 0.006], [1.845, 0.05, 0.052, 0, 0.006]]


def great(main, edge):
    out = [paint(band(GREAT, 24), main), paint(box((0, 1.648, -0.159), (0.105, 0.011, 0.012), 0.004), black)]
    out.append(paint(ridge([(0, 1.47, -0.166), (0, 1.62, -0.168), (0, 1.77, -0.152)], 0.012, 0.010), edge))
    out.append(paint(ridge([(-0.112, 1.672, -0.122), (0, 1.676, -0.166), (0.112, 1.672, -0.122)], 0.010, 0.010), edge))
    out.append(paint(band([[1.452, 0.163, 0.170, 0, 0], [1.482, 0.161, 0.170, 0, 0]], 24), edge))
    out.append(studs([(x, y, -0.156 + abs(x) * 0.28) for x in (-0.08, -0.05, 0.05, 0.08) for y in (1.53, 1.575)], black, 0.008))
    return out


hat('heaume', *great(iron, rim), paint(join([ridge([(0, 1.83, z), (0, 1.915 - abs(z) * 0.3, z + 0.015)], 0.014, 0.024, 44) for z in (-0.09, -0.045, 0.0, 0.045, 0.09)], 'cimier'), tunic))
spires = [] # le seigneur : une couronne de tours, pas de cornes
for k in range(7):
    a = math.tau * k / 7 - math.pi / 2
    x, z = math.cos(a) * 0.150, 0.004 + math.sin(a) * 0.160
    spires.append(spike((x, 1.77, z), (x * 1.18, 1.93 if k else 1.99, z * 1.18), 0.026, 5))
hat('heaume_seigneur', *great(rim, gold), paint(band([[1.745, 0.156, 0.166, 0, 0.004], [1.795, 0.152, 0.162, 0, 0.004]], 24), gold), paint(join(spires, 'tours'), gold))
cowl = lambda: fuse([ball((0, 1.655, 0.030), (0.150, 0.166, 0.156)), ball((0, 1.70, 0.12), (0.085, 0.09, 0.11), (0.6, 0, 0)), loft([[1.42, 0.185, 0.150, 0, 0.014], [1.55, 0.128, 0.120, 0, 0.02]])], 560, 0.010, 2,
                    cut=ball((0, 1.635, -0.115), (0.104, 0.105, 0.150)))
scarf = lambda: paint(fuse([ball((0, 1.545, -0.060), (0.104, 0.060, 0.088)), ball((0, 1.480, -0.075), (0.080, 0.060, 0.070))], 200, 0.010, 1), red)
hat('capuche', paint(cowl(), tunic), scarf())
hat('capuche_chef', paint(cowl(), tunic), scarf(), paint(join([ridge([(0, 1.80, 0.02 + 0.05 * k), (0, 1.93 - 0.02 * k, 0.09 + 0.07 * k)], 0.012, 0.022) for k in range(4)], 'crete'), red))
quill = lambda x, m, tall: paint(join([spike((x, 1.74, 0.02), (x * 1.25, 1.74 + tall, 0.16), 0.014, 5), fuse([ball((x * (1 + 0.05 * k), 1.80 + tall * 0.13 * k, 0.055 + 0.022 * k), (0.008, 0.036, 0.030 - 0.003 * k), (0.6, 0, 0), 2) for k in range(6)], 120, 0.006, 1)], 'plume'), m)
hat('chapeau_plume', disc(1.72, 0.270, 0.015, sage, 0.012, 26, 0.05), crown(1.70, 1.885, 0.050, sage), paint(band([[1.712, 0.141, 0.157, 0, 0.012], [1.742, 0.138, 0.154, 0, 0.012]], 20), gold), quill(0.138, plume, 0.26))
hat('coiffe', paint(fuse([ball((0, 1.665, 0.020), (0.138, 0.150, 0.150)), ball((0, 1.60, 0.085), (0.110, 0.115, 0.080))], 420, 0.010, 2, cut=ball((0, 1.60, -0.110), (0.102, 0.120, 0.125))), linen),
    paint(ridge([(-0.108, 1.60, -0.045), (-0.085, 1.70, -0.095), (0, 1.735, -0.118), (0.085, 1.70, -0.095), (0.108, 1.60, -0.045)], 0.010, 0.010), linen))
hat('bonnet', paint(fuse([ball((0, 1.715, 0.015), (0.134, 0.105, 0.150)), ball((0.03, 1.80, 0.06), (0.075, 0.055, 0.085))], 280, 0.010, 2, cut=box((0, 1.50, 0), (0.3, 0.20, 0.3), 0)), tunic),
    paint(band([[1.695, 0.140, 0.156, 0, 0.013], [1.732, 0.138, 0.154, 0, 0.013]], 20), tunic))
hat('beret', paint(fuse([ball((0.025, 1.775, 0.025), (0.205, 0.050, 0.210), (0.10, 0, -0.12))], 260, 0.010, 1), tunic),
    paint(band([[1.705, 0.138, 0.154, 0, 0.012], [1.745, 0.137, 0.153, 0, 0.012]], 20), tunic), quill(0.150, gold, 0.18))

total = 0
for ob in parts:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
unwrap(parts)
bake(parts, 1024, OUT + '/equipement.png', 16)
export(parts, OUT + '/equipement.glb')
