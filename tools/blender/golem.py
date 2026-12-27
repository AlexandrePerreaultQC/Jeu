"""Le golem de magma tombé du ciel (boss_view.gd) : blocs de basalte noircis, coulées et
fêlures de lave qui luisent. python golem.py <dossier>
Une pièce par os, dans le repère de son articulation. Matières « lueur… » : elles brillent."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from forme import *

OUT = os.path.abspath(sys.argv[1])
clear()
random.seed(11)
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
basalt = matter('basalte', C(38, 32, 34), C(82, 68, 66), 7, grain=0.6, ao=1.9)
crust = matter('croute', C(26, 20, 22), C(58, 44, 42), 14, grain=0.65, ao=1.7)
ash = matter('cendre', C(70, 62, 60), C(122, 110, 104), 18, grain=0.6, ao=1.4)
lava = matter('lueur_lave', C(232, 78, 12), C(255, 168, 40), 16, ao=0.05)
core = matter('lueur_coeur', C(255, 176, 40), C(255, 232, 130), 11, ao=0.05)
monsters = []


def part(name, pieces, angle=35):
    ob = join(pieces, name)
    soft(ob, angle)
    monsters.append(ob)


def rock(at, r, material=basalt, tris=110, rough=0.22):
    """Un bloc anguleux : une boule dont les sommets sont poussés au hasard."""
    ob = ball(at, r, (random.random(), random.random(), random.random()), detail=2)
    centre = vec(at)
    for v in ob.data.vertices:
        v.co = centre + (v.co - centre) * (1.0 + random.uniform(-rough, rough))
    ob.data.calc_loop_triangles()
    apply(ob, 'DECIMATE', ratio=min(1.0, tris / max(len(ob.data.loop_triangles), 1)))
    return paint(ob, material)


def vein(points, width=0.014):
    """Une coulée : mèches bout à bout, dans les deux sens pour qu'elle reste pleine."""
    bits = []
    for a, b in zip(points, points[1:]):
        bits += [spike(a, b, width, 4), spike(b, a, width, 4)]
    return paint(join(bits, 'coulee'), lava)


# --- Buste : un coeur en fusion, serré entre des blocs ---
body = [rock((0, 1.18, 0.02), (0.30, 0.34, 0.26), lava, 160, 0.10)]
body += [rock((0, 1.20, -0.20), (0.13, 0.15, 0.09), core, 60, 0.15)]
# poitrine, ventre, dos, bassin : entre eux, des jours d'où la lave se voit
for s in (-1, 1):
    body += [rock((s * 0.21, 1.33, -0.13), (0.22, 0.17, 0.17)), rock((s * 0.20, 1.05, -0.11), (0.17, 0.12, 0.15), crust),
             rock((s * 0.30, 1.16, 0.06), (0.17, 0.22, 0.20)), rock((s * 0.42, 1.44, 0.03), (0.24, 0.20, 0.23), basalt, 140, 0.28),
             rock((s * 0.50, 1.58, 0.06), (0.12, 0.13, 0.13), crust, 70, 0.35), rock((s * 0.18, 0.78, 0.0), (0.17, 0.13, 0.19))]
body += [rock((0, 1.45, 0.14), (0.34, 0.20, 0.24), basalt, 160), rock((0, 1.14, 0.22), (0.30, 0.24, 0.16), crust, 130),
         rock((0, 0.88, 0.02), (0.22, 0.12, 0.20), crust), rock((0, 1.55, 0.24), (0.18, 0.14, 0.15), crust, 90, 0.35)]
# tête basse, enfoncée entre les épaules, yeux et gueule en fusion
body += [rock((0, 1.62, -0.11), (0.19, 0.16, 0.19), basalt, 130, 0.12), rock((0, 1.71, -0.17), (0.20, 0.06, 0.13), crust, 70, 0.18),
         rock((0, 1.50, -0.20), (0.15, 0.07, 0.11), crust, 60, 0.15)]
body += [paint(ball((s * 0.075, 1.645, -0.295), (0.040, 0.022, 0.018), (0, 0, s * 0.35), detail=2), core) for s in (-1, 1)]
body += [paint(box((0, 1.555, -0.285), (0.085, 0.016, 0.02), 0.006), core)]
# cheminées du dos
for x, y, z, h in ((-0.22, 1.55, 0.24, 0.26), (0.10, 1.62, 0.20, 0.34), (0.30, 1.48, 0.22, 0.20)):
    body.append(paint(loft([[y - 0.10, 0.09, 0.09, x, z], [y + h * 0.5, 0.055, 0.055, x * 1.05, z + 0.03], [y + h, 0.040, 0.040, x * 1.08, z + 0.06]], 7), crust))
    body.append(paint(ball((x * 1.08, y + h, z + 0.06), (0.030, 0.020, 0.030), detail=1), core))
body += [vein([(-0.03, 1.46, -0.31), (-0.10, 1.34, -0.31), (-0.07, 1.25, -0.29)]), vein([(0.04, 1.08, -0.27), (0.14, 0.99, -0.25), (0.11, 0.90, -0.22)]),
         vein([(0.30, 1.40, -0.29), (0.38, 1.31, -0.24), (0.33, 1.24, -0.22)]), vein([(-0.36, 1.50, -0.19), (-0.46, 1.42, -0.20), (-0.44, 1.33, -0.17)]),
         vein([(0.0, 1.38, 0.39), (0.10, 1.22, 0.38), (0.03, 1.06, 0.36)]), vein([(-0.20, 1.30, 0.34), (-0.12, 1.12, 0.37)])]
part('golem_corps', body)

# --- Bras : épaule, coude en fusion, poing énorme ---
arm = [rock((0.0, -0.06, 0.0), (0.17, 0.17, 0.18)), rock((0.0, -0.25, 0.0), (0.12, 0.14, 0.13), crust, 90),
       rock((0.0, -0.39, 0.0), (0.09, 0.09, 0.09), lava, 60, 0.10), rock((0.0, -0.53, -0.01), (0.17, 0.16, 0.17), basalt, 130),
       rock((0.0, -0.73, -0.03), (0.22, 0.19, 0.22), basalt, 160, 0.24)]
arm += [rock((x, -0.88, -0.12), (0.075, 0.075, 0.09), crust, 50, 0.2) for x in (-0.13, 0.0, 0.13)]
arm += [vein([(0.10, -0.60, -0.15), (0.03, -0.70, -0.25), (0.09, -0.81, -0.22)], 0.018), vein([(-0.14, -0.66, -0.13), (-0.19, -0.76, -0.10)]),
        vein([(0.02, -0.20, -0.14), (-0.04, -0.33, -0.11)])]
part('golem_bras', arm)

# --- Jambe : courte et trapue ---
leg = [rock((0.0, -0.11, 0.0), (0.16, 0.16, 0.17)), rock((0.0, -0.31, -0.02), (0.09, 0.09, 0.10), lava, 60, 0.10),
       rock((0.0, -0.47, -0.01), (0.15, 0.17, 0.16), basalt, 130), rock((0.0, -0.63, -0.06), (0.19, 0.085, 0.23), crust, 110, 0.14)]
leg += [rock((0.0, -0.33, -0.12), (0.09, 0.09, 0.07), ash, 50), vein([(0.06, -0.42, -0.16), (0.10, -0.55, -0.15)])]
part('golem_jambe', leg)

total = 0
for ob in monsters:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
unwrap(monsters)
bake(monsters, 512, OUT + '/golem.png', 12)
export(monsters, OUT + '/golem.glb')
