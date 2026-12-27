"""Les pièces de la personnalisation : visage féminin, coiffures et barbes (src/game/cosmetics.gd).
python perso.py <dossier>
Une image à part (perso.png) : l'image du corps (corps.py) ne change pas. Mêmes matières et
mêmes cotes que corps.py ; « cheveux », « peau » et « galon » sont teintés par le jeu."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *
import forme

forme.ALONE = True

OUT = os.path.abspath(sys.argv[1])
clear()
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
skin = matter('peau', C(108, 104, 100), C(142, 140, 138), 14, grain=0.3, ao=0.9)
hair = matter('cheveux', C(88, 88, 88), C(168, 168, 168), 40, (3, 3, 0.4), grain=0.4)
trim = matter('galon', C(104, 104, 104), C(152, 152, 152), 20, weave=0.2, grain=0.4)
dark = matter('noir', C(24, 18, 16), C(38, 28, 24), 20)
white = matter('blanc', C(200, 192, 180), C(222, 214, 200), 20)
lips = matter('bouche', C(140, 62, 60), C(168, 82, 76))

parts = []


def part(name, pieces):
    ob = join(pieces, name)
    soft(ob)
    parts.append(ob)


def chain(points, radius, step=4, detail=2):
    """Une mèche qui suit des points (x, y, z, rayon relatif)."""
    out = []
    for a, b in zip(points, points[1:]):
        for f in range(step):
            p = [a[i] + (b[i] - a[i]) * f / step for i in range(4)]
            out.append(ball(p[:3], (p[3] * radius,) * 3, detail=detail))
    out.append(ball(points[-1][:3], (points[-1][3] * radius,) * 3, detail=detail))
    return out


def braid(points, radius):
    """Tresse : des nœuds qui alternent d'un côté puis de l'autre, noués au bout."""
    knots = []
    total = 12
    for k in range(total):
        t = k / (total - 1) * (len(points) - 1)
        i = min(int(t), len(points) - 2)
        p = [points[i][n] + (points[i + 1][n] - points[i][n]) * (t - i) for n in range(4)]
        side = (1 if k % 2 else -1) * radius * 0.28
        r = radius * p[3]
        knots.append(paint(ball((p[0] + side, p[1], p[2]), (r, r * 1.05, r * 0.8), (0, 0, side * 30), detail=2), hair))
    end = points[-1]
    knots.append(paint(ball((end[0], end[1] - 0.018, end[2]), (radius * 0.62, radius * 0.45, radius * 0.62), detail=2), trim))
    knots.append(paint(spike((end[0], end[1] - 0.02, end[2]), (end[0], end[1] - 0.075, end[2] - 0.006), radius * 0.6, 7), hair))
    return knots


# --- Visage féminin : mâchoire fine, petit nez, cils et lèvres ---
face = fuse([ball((0, 1.635, 0.0), (0.104, 0.126, 0.114)), ball((0, 1.570, -0.036), (0.064, 0.062, 0.076)),
             ball((0, 1.668, -0.084), (0.078, 0.018, 0.030)),
             ball((0, 1.615, -0.116), (0.010, 0.034, 0.016), (0.32, 0, 0)), ball((0, 1.595, -0.124), (0.013, 0.011, 0.012)),
             ball((0.048, 1.597, -0.082), (0.030, 0.026, 0.028)), ball((-0.048, 1.597, -0.082), (0.030, 0.026, 0.028)),
             ball((0, 1.528, -0.082), (0.022, 0.018, 0.022)),
             loft([[1.44, 0.048, 0.050, 0, 0.012], [1.56, 0.046, 0.050, 0, 0.012]])], 520, 0.007, 2)
head = [paint(face, skin)]
for s in (-1, 1):
    head.append(paint(ball((s * 0.039, 1.638, -0.097), (0.020, 0.0135, 0.012), detail=2), white))
    head.append(paint(ball((s * 0.037, 1.638, -0.106), (0.0098, 0.0115, 0.008), detail=2), dark))
    head.append(paint(box((s * 0.043, 1.652, -0.108), (0.024, 0.0032, 0.006), 0.0015, (0, s * 0.3, -s * 0.16)), dark))
    head.append(paint(box((s * 0.062, 1.655, -0.102), (0.007, 0.0026, 0.005), 0.001, (0, s * 0.4, -s * 0.7)), dark))
    head.append(paint(box((s * 0.043, 1.668, -0.110), (0.025, 0.0036, 0.007), 0.002, (0, s * 0.25, -s * 0.18)), hair))
head.append(paint(ball((0, 1.564, -0.108), (0.022, 0.0065, 0.008), detail=2), lips))
head.append(paint(ball((0, 1.554, -0.106), (0.018, 0.0075, 0.008), detail=2), lips))
part('visage_f', head)


# --- Orcs et elfes : des visages à nous ; même crâne que les humains, pour les coiffures ---
amber = matter('oeil_ambre', C(190, 110, 20), C(240, 170, 40), 20)
leaf = matter('oeil_feuille', C(40, 100, 80), C(80, 160, 130), 20)
ivory = matter('ivoire', C(196, 182, 140), C(236, 224, 188), 18)
maw = matter('babine', C(70, 34, 36), C(96, 50, 48), 14)


def orc(name, fine):
    """Arcade lourde, nez écrasé, mâchoire large et défenses qui remontent ; « fine » : femme."""
    jaw = 0.082 if fine else 0.104
    face = fuse([ball((0, 1.638, 0.0), (0.108, 0.126, 0.118)), ball((0, 1.545, -0.040), (jaw, 0.052, 0.082)),
                 ball((0, 1.672, -0.090), (0.094, 0.020 if fine else 0.028, 0.038)),
                 ball((0, 1.600, -0.108), (0.030, 0.026, 0.024)),
                 ball((0.020, 1.594, -0.116), (0.016, 0.014, 0.016)), ball((-0.020, 1.594, -0.116), (0.016, 0.014, 0.016)),
                 ball((0.060, 1.608, -0.076), (0.036, 0.026, 0.030)), ball((-0.060, 1.608, -0.076), (0.036, 0.026, 0.030)),
                 ball((0, 1.528, -0.104), (0.050 if fine else 0.064, 0.022, 0.024)),
                 loft([[1.44, 0.062 if fine else 0.084, 0.064, 0, 0.012], [1.56, 0.060 if fine else 0.080, 0.064, 0, 0.012]])], 620, 0.007, 2)
    head = [paint(face, skin)]
    for s in (-1, 1):
        head.append(paint(ball((s * 0.040, 1.645, -0.104), (0.017, 0.011, 0.010), detail=2), amber))
        head.append(paint(ball((s * 0.038, 1.645, -0.113), (0.0050, 0.0100, 0.005), detail=2), dark))
        head.append(paint(box((s * 0.044, 1.668, -0.124), (0.030, 0.0050 if fine else 0.0085, 0.008), 0.003, (0, s * 0.3, -s * 0.30)), hair))
        head.append(paint(ball((s * 0.014, 1.588, -0.132), (0.0062, 0.0048, 0.006), detail=2), dark))
        tusk = 0.052 if fine else 0.078
        head.append(paint(spike((s * 0.036, 1.532, -0.118), (s * 0.052, 1.532 + tusk, -0.134), 0.0145, 8), ivory))
        # Oreilles larges en pointe, un anneau à l'une.
        head.append(paint(spike((s * 0.100, 1.620, 0.000), (s * 0.198, 1.668, 0.030), 0.034, 6), skin))
    head.append(paint(ball((0.150, 1.618, 0.010), (0.014, 0.018, 0.006), detail=2), trim))
    head.append(paint(ball((0, 1.543, -0.124), (0.040 if fine else 0.052, 0.0085, 0.010), detail=2), maw))
    part(name, head)


def elf(name, fine):
    """Visage long et pointu, yeux en amande, longues oreilles effilées ; « fine » : femme."""
    face = fuse([ball((0, 1.638, 0.0), (0.104, 0.128, 0.114)), ball((0, 1.562, -0.042), (0.052 if fine else 0.062, 0.066, 0.070)),
                 ball((0, 1.668, -0.084), (0.076, 0.015, 0.028)),
                 ball((0, 1.616, -0.116), (0.0090, 0.042, 0.016), (0.28, 0, 0)), ball((0, 1.590, -0.124), (0.011, 0.010, 0.012)),
                 ball((0.052, 1.610, -0.080), (0.028, 0.018, 0.026)), ball((-0.052, 1.610, -0.080), (0.028, 0.018, 0.026)),
                 ball((0, 1.514, -0.078), (0.016 if fine else 0.022, 0.018, 0.020)),
                 loft([[1.44, 0.044 if fine else 0.054, 0.048, 0, 0.012], [1.56, 0.042 if fine else 0.052, 0.048, 0, 0.012]])], 520, 0.007, 2)
    head = [paint(face, skin)]
    for s in (-1, 1):
        head.append(paint(ball((s * 0.040, 1.638, -0.097), (0.022, 0.0095, 0.012), (0, 0, s * 18), detail=2), white))
        head.append(paint(ball((s * 0.038, 1.639, -0.106), (0.0095, 0.0090, 0.008), detail=2), leaf))
        head.append(paint(ball((s * 0.038, 1.639, -0.1125), (0.0042, 0.0060, 0.003), detail=2), dark))
        head.append(paint(box((s * 0.046, 1.672, -0.108), (0.028, 0.0032 if fine else 0.0048, 0.007), 0.002, (0, s * 0.25, -s * 0.42)), hair))
        if fine:
            head.append(paint(box((s * 0.045, 1.651, -0.107), (0.022, 0.0028, 0.005), 0.001, (0, s * 0.3, -s * 0.34)), dark))
        # La longue oreille, couchée vers l'arrière : sa pointe dépasse les cheveux et le chaperon.
        head.append(paint(fuse(chain([(s * 0.098, 1.618, -0.006, 1.0), (s * 0.152, 1.662, 0.020, 0.75), (s * 0.205, 1.728, 0.055, 0.10)], 0.028, 6), 90, 0.005, 1), skin))
    head.append(paint(ball((0, 1.560, -0.104), (0.020, 0.0060 if fine else 0.0040, 0.008), detail=2), lips))
    part(name, head)


orc('visage_orc', False)
orc('visage_orc_f', True)
elf('visage_elfe', False)
elf('visage_elfe_f', True)


# --- Coiffures tête nue : une calotte commune, puis ce qui la distingue ---
def cap(volume=1.0):
    return paint(fuse([ball((0, 1.70, 0.020), (0.126 * volume, 0.086 * volume, 0.136 * volume)), ball((0, 1.63, 0.070), (0.114, 0.110, 0.078)),
                       ball((0.048, 1.730, -0.055), (0.068, 0.042, 0.074)), ball((-0.052, 1.722, -0.048), (0.064, 0.042, 0.074))], 420, 0.010, 2,
                      cut=ball((0, 1.598, -0.105), (0.100, 0.112, 0.112))), hair)


def fringe():
    out = [spike((x, 1.752, -0.085), (x * 1.5 + 0.03, 1.690 - abs(x) * 0.35, -0.134), 0.026, 6) for x in (-0.065, -0.035, -0.005, 0.03, 0.062)]
    return paint(join(out, 'frange'), hair)


def side_locks(low, front):
    """Les deux mèches qui tombent devant les épaules."""
    out = []
    for s in (-1, 1):
        out += chain([(s * 0.098, 1.66, -0.050, 1.0), (s * 0.108, 1.57, -0.080, 1.0), (s * 0.112, 1.50, -0.165, 0.95),
                      (s * 0.118, (1.50 + low) / 2, front - 0.01, 0.8), (s * 0.112, low, front, 0.35)], 0.030, 5)
    return paint(fuse(out, 260, 0.008, 2), hair)


# Longs : un rideau dans le dos, par-dessus la pèlerine.
curtain = fuse([ball((0, 1.665, 0.072), (0.130, 0.105, 0.095)), ball((0, 1.565, 0.135), (0.130, 0.095, 0.066)),
                ball((0, 1.475, 0.195), (0.128, 0.085, 0.040)), ball((0, 1.390, 0.232), (0.105, 0.085, 0.026)),
                ball((0.085, 1.56, 0.055), (0.048, 0.110, 0.070)), ball((-0.085, 1.56, 0.055), (0.048, 0.110, 0.070))], 420, 0.010, 2)
tips = [spike((x, 1.385, 0.232), (x * 1.25, 1.285 - 0.025 * math.cos(x * 55), 0.238), 0.028, 6) for x in (-0.07, -0.035, 0.0, 0.035, 0.07)]
part('chev_longs', [cap(1.04), fringe(), paint(curtain, hair), paint(join(tips, 'pointes'), hair), side_locks(1.40, -0.212)])
part('pan_longs', [side_locks(1.33, -0.232)])

# Queue de cheval : haute, nouée d'un ruban à la couleur des parements.
tail = fuse(chain([(0, 1.725, 0.135, 0.9), (0, 1.720, 0.200, 1.25), (0, 1.640, 0.235, 1.2), (0, 1.520, 0.232, 0.9), (0.012, 1.400, 0.250, 0.35)], 0.046, 5), 320, 0.010, 2)
part('chev_queue', [cap(), fringe(), paint(tail, hair), paint(ball((0, 1.722, 0.150), (0.036, 0.036, 0.022), (-0.5, 0, 0), detail=2), trim)])
over = fuse(chain([(0.085, 1.600, 0.040, 0.8), (0.125, 1.545, -0.060, 1.0), (0.138, 1.480, -0.185, 1.05), (0.142, 1.390, -0.235, 0.75), (0.130, 1.300, -0.240, 0.3)], 0.042, 5), 260, 0.009, 2)
part('pan_queue', [paint(over, hair), paint(ball((0.128, 1.540, -0.072), (0.040, 0.020, 0.040), (0.6, 0, 0), detail=2), trim)])

# Deux tresses qui retombent devant.
plaits = []
for s in (-1, 1):
    plaits += braid([(s * 0.098, 1.605, -0.035, 0.9), (s * 0.122, 1.525, -0.125, 1.0), (s * 0.132, 1.440, -0.225, 0.95), (s * 0.128, 1.330, -0.232, 0.8)], 0.034)
part('pan_tresses', plaits)
plaits = []
for s in (-1, 1):
    plaits += braid([(s * 0.098, 1.605, -0.035, 0.9), (s * 0.122, 1.525, -0.125, 1.0), (s * 0.132, 1.440, -0.225, 0.95), (s * 0.128, 1.330, -0.232, 0.8)], 0.034)
part('chev_tresses', [cap(), fringe()] + plaits)

# Crête : des épis dressés du front à la nuque, le reste ras.
crest = []
for k in range(11):
    a = -0.95 + k * 0.25
    base = (0, 1.645 + math.cos(a) * 0.118, math.sin(a) * 0.116)
    out = 0.085 + 0.030 * math.cos(a)
    tip = (0, base[1] + math.cos(a * 0.85) * out, base[2] + math.sin(a * 0.85) * out + 0.018)
    crest.append(spike(base, tip, 0.031, 6))
ridge = fuse(chain([(0, 1.71, -0.092, 0.7), (0, 1.758, -0.028, 1.0), (0, 1.758, 0.050, 1.0), (0, 1.70, 0.108, 1.0), (0, 1.615, 0.116, 0.7)], 0.030, 4), 160, 0.009, 1)
part('chev_crete', [paint(ridge, hair), paint(join(crest, 'epis'), hair)])


# --- Barbes ---
def stache(width=1.0):
    out = []
    for s in (-1, 1):
        out += chain([(s * 0.004, 1.573, -0.122, 1.0), (s * 0.030 * width, 1.567, -0.118, 0.85), (s * 0.052 * width, 1.548, -0.103, 0.3)], 0.0125, 5, 1)
    return out


# Courte : un collier ras qui suit la mâchoire, et une fine moustache.
short = fuse([ball((0, 1.522, -0.078), (0.060, 0.030, 0.040)), ball((0.052, 1.548, -0.060), (0.024, 0.036, 0.038)),
              ball((-0.052, 1.548, -0.060), (0.024, 0.036, 0.038))] + stache(0.85), 260, 0.006, 1)
part('barbe_courte', [paint(short, hair)])
long = fuse([ball((0, 1.530, -0.078), (0.078, 0.050, 0.052)), ball((0, 1.470, -0.135), (0.062, 0.070, 0.042)), ball((0, 1.400, -0.168), (0.044, 0.068, 0.030)),
             ball((0.064, 1.565, -0.045), (0.026, 0.055, 0.045)), ball((-0.064, 1.565, -0.045), (0.026, 0.055, 0.045))] + stache(1.2), 420, 0.007, 2)
points = [spike((x, 1.385, -0.168), (x * 0.7, 1.300 + abs(x) * 0.9, -0.182), 0.022, 6) for x in (-0.028, 0.0, 0.028)]
part('barbe_longue', [paint(long, hair), paint(join(points, 'pointes'), hair),
                      paint(ball((0, 1.398, -0.170), (0.047, 0.012, 0.034), detail=2), trim)])
big = fuse(stache(1.55), 160, 0.005, 1)
part('moustache', [paint(big, hair)])

total = 0
for ob in parts:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
unwrap(parts)
bake(parts, 1024, OUT + '/perso.png')
export(parts, OUT + '/perso.glb')
