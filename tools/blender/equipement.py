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
ANKLE = -0.335 # comme corps.py : la tige reste à la jambe, le pied tourne


def boot(level, main, edge, top):
    out = [paint(fuse([loft([[ANKLE, 0.074, 0.082, 0, 0.009], [-0.30, 0.080, 0.088, 0, 0.012], [top, 0.104, 0.112, 0, 0.012]]),
                       ball((0, ANKLE, 0.008), (0.076, 0.070, 0.084))], 200, 0.012, 2), main)]
    out.append(paint(band([[top - 0.045, 0.110, 0.118, 0, 0.012], [top + 0.012, 0.114, 0.122, 0, 0.012]], 16), edge))
    foot = [paint(fuse([ball((0, ANKLE, 0.008), (0.076, 0.070, 0.084)), loft([[-0.400, 0.078, 0.088, 0, 0.010], [ANKLE, 0.074, 0.082, 0, 0.009]]),
                        ball((0, -0.368, -0.052), (0.080, 0.056, 0.138)), ball((0, -0.380, -0.128), (0.073, 0.043, 0.072))], 240, 0.012, 2), main)]
    foot.append(paint(band([[-0.418, 0.084, 0.170, 0, -0.047], [-0.394, 0.086, 0.172, 0, -0.047]], 16), black))
    if level == 1:
        for y in (-0.235, -0.285):
            out.append(paint(band([[y - 0.010, 0.094, 0.102, 0, 0.011], [y + 0.010, 0.095, 0.103, 0, 0.011]], 14), edge))
    else: # bout ferré
        foot.append(paint(fuse([ball((0, -0.378, -0.150), (0.070, 0.046, 0.062))], 90, 0.010, 1), edge))
        out.append(paint(ridge([(0, -0.29, -0.088), (0, top - 0.05, -0.104)], 0.010, 0.010), edge))
    if level == 3: # plumes à la cheville
        for s in (-1, 1):
            for k in range(3):
                out.append(paint(spike((s * 0.096, -0.29 + k * 0.032, 0.03), (s * (0.125 + 0.012 * k), -0.235 + k * 0.060, 0.165 + 0.02 * k), 0.022, 5), plume))
    part('botte_%d' % level, out)
    part('pied_botte_%d' % level, foot)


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

# --- Tenues de métier : posées sur le buste de corps.py ---
PROFILE = [[0.565, 0.262, 0.205, 0.005], [0.70, 0.250, 0.196, 0.004], [0.86, 0.216, 0.162, 0.0], [0.95, 0.200, 0.146, 0.0],
           [1.12, 0.230, 0.156, 0.0], [1.28, 0.268, 0.170, 0.002], [1.39, 0.272, 0.152, 0.008], [1.45, 0.185, 0.118, 0.010], [1.50, 0.10, 0.09, 0.012]]


def girth(y):
    for p, q in zip(PROFILE, PROFILE[1:]):
        if y <= q[0]:
            f = max(0.0, (y - p[0]) / (q[0] - p[0]))
            return [p[k] + (q[k] - p[k]) * f for k in (1, 2, 3)]
    return PROFILE[-1][1:]


def drape(rows, material, grow=0.012, back=False, thick=0.010, seg=8):
    """Étoffe plaquée sur le buste ; rows : [y, bord gauche, bord droit]."""
    way = 1 if back else -1
    outer, inner = [], []
    for y, a, b in rows:
        rx, rz, off = girth(y)
        for k in range(seg + 1):
            x = a + (b - a) * k / seg
            for g, store in ((grow + thick, outer), (grow - 0.02, inner)):
                q = min(abs(x) / (rx + g), 0.995)
                store.append((x, y, off + way * (rz + g) * math.sqrt(1 - q * q)))
    n, w = len(outer), seg + 1
    faces = []
    for r in range(len(rows) - 1):
        for k in range(seg):
            i = r * w + k
            faces += [(i, i + 1, i + w + 1, i + w), (n + i, n + i + w, n + i + w + 1, n + i + 1)]
    edge = [k for k in range(w)] + [r * w + seg for r in range(1, len(rows))] + [(len(rows) - 1) * w + k for k in range(seg - 1, -1, -1)] + [r * w for r in range(len(rows) - 2, 0, -1)]
    faces += [(i, j, n + j, n + i) for i, j in zip(edge, edge[1:] + edge[:1])]
    return paint(mesh('etoffe', outer + inner, faces), material)


def around(y0, y1, grow, material):
    a, b = girth(y0), girth(y1)
    return paint(band([[y0, a[0] + grow, a[1] + grow, 0, a[2]], [(y0 + y1) / 2, (a[0] + b[0]) / 2 + grow + 0.006, (a[1] + b[1]) / 2 + grow + 0.006, 0, b[2]], [y1, b[0] + grow, b[1] + grow, 0, b[2]]], 24), material)


def strap(x0, y0, x1, y1, material, back=False, wide=0.036):
    rows = [[y0 + (y1 - y0) * k / 7, x0 + (x1 - x0) * k / 7 - wide, x0 + (x1 - x0) * k / 7 + wide] for k in range(8)]
    return drape(rows, material, 0.010, back, 0.010, 2)


def fur(material, grow=0.0):
    tufts = []
    for k in range(26):
        a = math.tau * k / 26
        tufts.append(ball((math.cos(a) * (0.205 + grow), 1.455 + 0.012 * math.sin(k * 2.4), 0.010 + math.sin(a) * (0.150 + grow * 0.6)), (0.060, 0.044, 0.050), detail=2))
    return paint(fuse(tufts, 420, 0.012, 1), material)


pelt = matter('fourrure', C(150, 134, 112), C(226, 214, 192), 34, (1, 2, 1), grain=0.6, ao=1.3)
murk = matter('fourrure_sombre', C(52, 42, 36), C(104, 88, 74), 34, (1, 2, 1), grain=0.6, ao=1.3)
wine = matter('pourpre', C(64, 14, 22), C(112, 30, 40), 9, weave=0.13, grain=0.35)
purse = lambda x, m: paint(fuse([ball((x, 0.80, -0.085), (0.052, 0.066, 0.046)), ball((x, 0.862, -0.085), (0.030, 0.024, 0.028))], 130, 0.009, 1), m)
SKIRT = [0.60, 0.70, 0.80, 0.90]
part('tenue_fermier', [drape([[y, -0.150, 0.150] for y in SKIRT + [1.00, 1.10]] + [[1.19, -0.120, 0.120]], linen, 0.026), drape([[0.70, -0.075, 0.075], [0.78, -0.080, 0.080]], linen, 0.036)] +
     [strap(s * 0.105, 1.18, s * 0.135, 1.455, leather, wide=0.020) for s in (-1, 1)] + [strap(s * 0.105, 1.00, s * 0.135, 1.455, leather, True, 0.020) for s in (-1, 1)])
part('tenue_villageois', [drape([[y, -0.140, 0.140] for y in [0.58] + SKIRT[1:] + [1.00]] + [[1.10, -0.115, 0.115]], leather, 0.026), around(0.880, 0.950, 0.018, dark),
     paint(box((0.205, 0.80, -0.075), (0.014, 0.080, 0.014), 0.005), straw), paint(box((0.205, 0.875, -0.075), (0.026, 0.020, 0.040), 0.006), iron)])
part('tenue_bourgeois', [drape([[y, -0.120 - (0.95 - y) * 0.10, 0.120 + (0.95 - y) * 0.10] for y in SKIRT], tunic, 0.022), around(0.885, 0.945, 0.016, gold),
     paint(band([[1.425, 0.215, 0.150, 0, 0.010], [1.470, 0.185, 0.142, 0, 0.012], [1.500, 0.120, 0.112, 0, 0.012]], 24), linen),
     studs([(0, y, -0.178 - (0.012 if y > 1.1 else 0)) for y in (1.04, 1.12, 1.20, 1.28)], gold, 0.013)])
part('tenue_pauvre', [drape([[1.02, -0.165, -0.050], [1.17, -0.170, -0.040]], linen, 0.004, seg=4), drape([[0.66, 0.055, 0.180], [0.80, 0.045, 0.165]], dark, 0.012, seg=4),
     drape([[1.10, 0.02, 0.15], [1.24, 0.03, 0.17]], leather, 0.004, True, seg=4), paint(ridge([(-0.20, 0.905, -0.10), (0, 0.90, -0.185), (0.20, 0.905, -0.10)], 0.013, 0.013), straw)])
part('tenue_marchand', [paint(fuse([ball((0, 1.02, -0.075), (0.212, 0.180, 0.150))], 260, 0.012, 1), tunic), fur(pelt), around(0.872, 0.920, 0.030, gold), purse(0.225, leather),
     paint(join([ball((math.sin(a) * 0.125, 1.34 - math.cos(a) * 0.125, -0.195 - 0.026 * math.cos(a)), (0.014, 0.014, 0.010), detail=1) for a in [-1.5 + 0.2 * k for k in range(16)]], 'chaine'), gold),
     paint(ball((0, 1.195, -0.222), (0.034, 0.036, 0.012), detail=2), gold)])
pack = [paint(fuse([box((0, 1.17, 0.275), (0.200, 0.290, 0.112), 0.05)], 220, 0.014, 2), straw), paint(fuse([ball((-0.06, 1.51, 0.27), (0.150, 0.080, 0.105)), ball((0.10, 1.50, 0.28), (0.095, 0.075, 0.090))], 220, 0.012, 2), red)]
pack += [paint(box((0, y, 0.275), (0.208, 0.012, 0.120), 0.008), leather) for y in (0.98, 1.17, 1.36)]
pack += [paint(ridge([(-0.20, 1.60, 0.30), (0.20, 1.60, 0.30)], 0.045, 0.045), linen), purse(0.215, leather)] + [strap(s * 0.130, 0.96, s * 0.150, 1.455, leather, wide=0.024) for s in (-1, 1)]
part('tenue_colporteur', pack)
part('tenue_milice', [strap(-0.185, 0.93, 0.165, 1.445, leather), strap(-0.185, 0.93, 0.165, 1.445, leather, True), paint(box((0.0, 1.20, -0.186), (0.030, 0.024, 0.008), 0.005), iron)])


def tabard(back):
    return drape([[0.575, -0.165, 0.165]] + [[y, -0.155, 0.155] for y in SKIRT[1:]] + [[1.00, -0.150, 0.150], [1.15, -0.155, 0.155], [1.30, -0.160, 0.160], [1.42, -0.135, 0.135]], tunic, 0.026, back)


hem = lambda back, m: drape([[0.572, -0.168, 0.168], [0.605, -0.166, 0.166]], m, 0.030, back)
part('tenue_soldat', [tabard(False), tabard(True), hem(False, linen), hem(True, linen), around(0.885, 0.940, 0.036, leather)] +
     [drape([[1.00, -0.024, 0.024], [1.15, -0.024, 0.024], [1.33, -0.024, 0.024]], linen, 0.031, b, seg=2) for b in (False, True)] + [drape([[1.17, -0.095, 0.095], [1.215, -0.095, 0.095]], linen, 0.031, b) for b in (False, True)])
part('tenue_garde', [tabard(False), tabard(True), hem(False, gold), hem(True, gold), around(0.885, 0.940, 0.036, dark)] +
     [drape([[1.13, -0.152, 0.152], [1.21, -0.154, 0.154]], gold, 0.031, b) for b in (False, True)] + [paint(ball((0, 1.31, -0.212), (0.044, 0.044, 0.010), detail=2), gold)])
sash = [around(0.865, 0.965, 0.020, red), drape([[0.62, 0.075, 0.150], [0.75, 0.070, 0.145], [0.90, 0.065, 0.140]], red, 0.032, seg=3), strap(-0.185, 0.96, 0.165, 1.445, dark), strap(-0.185, 0.96, 0.165, 1.445, dark, True)]
sash += [paint(box((0.03 * k - 0.06, 1.12 + 0.045 * k, -0.194), (0.007, 0.034, 0.010), 0.003, (0, 0, 0.5)), iron) for k in range(4)]
copy = lambda obs: [bpy.data.objects.new(o.name, o.data.copy()) for o in obs]


def bandit(chief):
    out = copy(sash)
    for o in out:
        bpy.context.collection.objects.link(o)
    out.append(paint(fuse([ball((-0.320, 1.41, 0), (0.115, 0.085, 0.120), (0, 0, 0.3))], 130, 0.012, 1), red))
    if chief:
        out += [fur(murk, 0.03), cape(0.62, 0.20, wine)]
    return out


def cape(low, wide, material):
    """Cape dans le dos : plis au bas, serrée aux épaules."""
    verts, faces, seg, rows = [], [], 18, 7
    for r in range(rows):
        f = r / (rows - 1)
        y = 1.46 + (low - 1.46) * f
        for k in range(seg + 1):
            a = -1.0 + 2.0 * k / seg
            fold = 0.020 * f * math.sin(a * 13)
            x = a * (0.225 + (wide - 0.10) * f)
            verts.append((x, y, 0.150 + 0.16 * f + fold - 0.055 * a * a * (1 - f * 0.6)))
    for r in range(rows - 1):
        for k in range(seg):
            i = r * (seg + 1) + k
            faces.append((i, i + 1, i + seg + 2, i + seg + 1))
    ob = mesh('cape', verts, faces)
    apply(ob, 'SOLIDIFY', thickness=0.014, offset=0.0)
    return paint(ob, material)


part('tenue_bandit', bandit(False))
part('tenue_chef', bandit(True))
for o in sash:
    bpy.data.objects.remove(o)
lordly = [cape(0.20, 0.32, wine), fur(pelt, 0.035), around(0.865, 0.940, 0.026, gold), tabard(False), hem(False, gold), paint(ball((0, 1.24, -0.205), (0.060, 0.070, 0.014), detail=2), gold), paint(ball((0, 1.24, -0.218), (0.028, 0.034, 0.012), detail=2), red)]
for s in (-1, 1):
    lordly += shoulder(s, gold, bronze, 0.135, 3)
part('tenue_seigneur', lordly)
part('tenue_musicien', [around(0.872, 0.935, 0.018, gold), cape(0.86, 0.14, sage), paint(band([[1.400, 0.290, 0.180, 0, 0.008], [1.452, 0.215, 0.150, 0, 0.010], [1.500, 0.115, 0.108, 0, 0.012]], 24), sage), paint(ball((0.10, 1.40, -0.175), (0.024, 0.024, 0.010), detail=2), gold)])
part('tenue_patron', [drape([[0.94, s * 0.055, s * 0.175], [1.10, s * 0.050, s * 0.190], [1.30, s * 0.055, s * 0.215], [1.43, s * 0.085, s * 0.170]], leather, 0.012, seg=5) for s in (-1, 1)] +
     [drape([[0.94, -0.17, 0.17], [1.10, -0.19, 0.19], [1.30, -0.215, 0.215], [1.43, -0.15, 0.15]], leather, 0.012, True), drape([[y, -0.150, 0.150] for y in SKIRT], linen, 0.024),
      paint(band([[0.72, 0.040, 0.040, 0.232, -0.085], [0.80, 0.036, 0.036, 0.232, -0.085], [0.812, 0.040, 0.040, 0.232, -0.085]], 12), iron)])
quiver = [paint(fuse([loft([[-0.30, 0.050, 0.044, 0, 0], [0.22, 0.066, 0.058, 0, 0], [0.24, 0.070, 0.062, 0, 0]], 14)], 160, 0.010, 1), leather)]
quiver += [paint(box((x, 0.34, z), (0.016, 0.055, 0.003), 0.002, (0, x * 9, 0)), plume) for x, z in ((-0.03, 0.01), (0.0, -0.02), (0.03, 0.015), (0.005, 0.03))]
q = join(quiver, 'carquois')
q.data.transform(Matrix.Translation(vec((0.05, 1.20, 0.225))) @ Euler((0, 0.45, 0)).to_matrix().to_4x4())
part('carquois', [q])

total = 0
for ob in parts:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
unwrap(parts)
bake(parts, 1024, OUT + '/equipement.png', 16)
export(parts, OUT + '/equipement.glb')
