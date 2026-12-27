"""La barque du débarquement (view/boat_view.gd) : coque à clins, bancs, mât et voile gonflée.
python barque.py <dossier>
Repère : la proue vers -z, la ligne de flottaison à y = 0. Matières « tunique » et « galon » :
la toile et ses bandes, teintées par le jeu."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *

OUT = os.path.abspath(sys.argv[1])
clear()
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
plank = matter('bordage', C(92, 58, 34), C(158, 108, 66), 9, stretch=(1, 0.18, 1), grain=0.5, ao=1.5)
dark = matter('membrure', C(62, 38, 24), C(108, 70, 42), 12, grain=0.5, ao=1.4)
deck = matter('plancher', C(120, 86, 54), C(178, 136, 90), 9, stretch=(1, 0.2, 1), grain=0.5, ao=1.6)
rope = matter('corde', C(150, 124, 84), C(196, 170, 122), 60, ao=0.4)
cloth = matter('tunique', (0.62, 0.62, 0.62), (0.98, 0.98, 0.98), 5, weave=0.05, ao=0.3)
band = matter('galon', (0.62, 0.62, 0.62), (0.98, 0.98, 0.98), 5, weave=0.05, ao=0.3)
boats = []

BOW, STERN = -3.2, 2.7
STATIONS, STRAKES = 14, 6
LAP = 0.022 # chaque planche recouvre celle du dessous


def section(z):
    """Demi-largeur, hauteur du bord et de la quille à cette longueur."""
    u = (z - BOW) / (STERN - BOW)
    full = math.sin(math.pi * min(max(u, 0.0), 1.0) ** 0.86) ** 0.62
    rise = abs(u - 0.52) * 2.0
    return 1.12 * full + 0.035, 0.62 + 0.58 * rise ** 2.6, -0.34 + 0.42 * rise ** 4


def skin(z, v, off=0.0):
    """Un point du bordé : v de 0 (quille) à 1 (bord)."""
    half, top, keel = section(z)
    a = v * math.pi * 0.5
    x = half * math.sin(a) ** 0.72 if v > 0 else 0.0
    return x + off, keel + (top - keel) * (1.0 - math.cos(a)) ** 0.86


def strake(side, i):
    verts, faces = [], []
    lo, hi = i / STRAKES, (i + 1) / STRAKES
    for k in range(STATIONS + 1):
        z = BOW + (STERN - BOW) * k / STATIONS
        for v, off in ((max(lo - 0.02, 0.0), LAP if i else 0.0), ((lo + hi) / 2, LAP * 0.5), (hi, 0.0)):
            x, y = skin(z, v, off)
            verts.append((side * x, y, z))
    for k in range(STATIONS):
        for j in range(2):
            a = k * 3 + j
            faces.append((a, a + 1, a + 4, a + 3))
    ob = mesh('clin', verts, faces)
    apply(ob, 'SOLIDIFY', thickness=0.035, offset=0.0)
    return paint(ob, plank)


def beam(points, r, material, seg=6):
    """Une pièce longue le long d'une suite de points (repère du jeu)."""
    verts, faces = [], []
    for k, p in enumerate(points):
        a, b = Vector(points[max(k - 1, 0)]), Vector(points[min(k + 1, len(points) - 1)])
        d = (b - a).normalized()
        side = d.cross(Vector((0, 1, 0.01))).normalized()
        up = side.cross(d)
        rr = r[k] if isinstance(r, (list, tuple)) else r
        verts += [tuple(Vector(p) + (side * math.cos(math.tau * j / seg) + up * math.sin(math.tau * j / seg)) * rr) for j in range(seg)]
    for k in range(len(points) - 1):
        faces += [(k * seg + j, k * seg + (j + 1) % seg, (k + 1) * seg + (j + 1) % seg, (k + 1) * seg + j) for j in range(seg)]
    n = len(points) - 1
    faces += [tuple(range(seg)), tuple(n * seg + j for j in range(seg))]
    return paint(mesh('piece', verts, faces), material)


hull = [strake(s, i) for s in (-1, 1) for i in range(STRAKES)]
line = [BOW + (STERN - BOW) * k / 12 for k in range(13)]
for s in (-1, 1): # lisse du bord
    hull.append(beam([(s * section(z)[0], section(z)[1] + 0.02, z) for z in line], 0.055, dark))
hull.append(beam([(0, section(z)[2] - 0.03, z) for z in line], 0.06, dark)) # quille
# Étrave et étambot : ils montent en se recourbant.
hull.append(beam([(0, 0.05, BOW + 0.10), (0, 0.62, BOW - 0.02), (0, 1.22, BOW - 0.12), (0, 1.62, BOW - 0.30), (0, 1.86, BOW - 0.24), (0, 1.84, BOW - 0.08)], [0.09, 0.09, 0.085, 0.075, 0.06, 0.05], dark, 7))
hull.append(beam([(0, 0.05, STERN - 0.08), (0, 0.65, STERN + 0.02), (0, 1.24, STERN + 0.10), (0, 1.52, STERN + 0.22)], [0.09, 0.09, 0.08, 0.06], dark, 7))
for z in (-2.2, -1.35, -0.5, 0.45, 1.3, 2.05): # membrures
    for s in (-1, 1):
        hull.append(beam([(s * max(skin(z, v)[0] - 0.045, 0.0), skin(z, v)[1] + 0.03, z) for v in (0.05, 0.35, 0.6, 0.8, 1.0)], 0.035, dark, 5))
for k in range(-3, 4): # plancher
    hull.append(paint(box((k * 0.17, -0.08, -0.15), (0.078, 0.02, 2.0 - abs(k) * 0.16), 0.008), deck))
for z in (-1.7, -0.1, 1.45): # bancs
    half, top, _ = section(z)
    hull.append(paint(box((0, 0.34, z), (half - 0.09, 0.03, 0.15), 0.012), deck))
# Mât, vergue, haubans
hull.append(beam([(0, -0.1, -0.42), (0, 2.2, -0.42), (0, 4.55, -0.42)], [0.095, 0.08, 0.05], dark, 8))
hull.append(beam([(-1.55, 4.02, -0.52), (0, 4.10, -0.52), (1.55, 4.02, -0.52)], [0.035, 0.055, 0.035], dark))
for foot in ((0, 1.6, BOW - 0.16), (0, 1.3, STERN + 0.08), (1.05, 0.72, 0.5), (-1.05, 0.72, 0.5)):
    hull.append(beam([(0, 4.42, -0.42), foot], 0.014, rope, 4))
for s in (-1, 1): # écoutes, du coin de la voile au bord
    hull.append(beam([(s * 1.40, 1.45, -0.62), (s * 0.95, 0.72, 1.3)], 0.012, rope, 4))
# Gouvernail : un aviron sur le flanc arrière
hull.append(beam([(1.02, 1.35, 2.30), (1.06, 0.55, 2.02), (1.10, -0.35, 1.72)], [0.028, 0.032, 0.03], deck))
hull.append(paint(box((1.10, -0.45, 1.69), (0.025, 0.30, 0.13), 0.012, (0.35, 0, 0)), deck))
# Un coffre et un rouleau de corde à bord
hull.append(paint(box((-0.35, 0.12, 0.70), (0.26, 0.17, 0.17), 0.02), dark))
hull.append(paint(loft([[-0.05, 0.19, 0.19, 0.42, 0.72], [0.02, 0.21, 0.21, 0.42, 0.72], [0.09, 0.18, 0.18, 0.42, 0.72]], 10), rope))
boats.append(soft(join(hull, 'barque_coque'), 40))

# --- Voile : gonflée vers la proue, à bandes ---
COLS, ROWS = 12, 8


def sail_at(u, v):
    wide = 1.50 - 0.10 * v
    x = (u - 0.5) * 2.0 * wide
    belly = math.sin(math.pi * u) ** 0.8 * math.sin(math.pi * (0.10 + 0.86 * v)) * 0.62
    return x, 4.00 - 2.55 * v + 0.10 * math.sin(math.pi * u) * v, -0.56 - belly


def cloths(first, last, material):
    verts, faces = [], []
    for c in range(first, last + 1):
        verts += [sail_at(c / COLS, r / ROWS) for r in range(ROWS + 1)]
    n = ROWS + 1
    for c in range(last - first):
        faces += [(c * n + r, c * n + r + 1, (c + 1) * n + r + 1, (c + 1) * n + r) for r in range(ROWS)]
    ob = mesh('toile', verts, faces)
    apply(ob, 'SOLIDIFY', thickness=0.02, offset=0.0)
    return paint(ob, material)


sail = [cloths(k, k + 2, band if k % 4 == 2 else cloth) for k in range(0, COLS, 2)]
boats.append(soft(join(sail, 'barque_voile'), 60))

for ob in boats:
    ob.data.calc_loop_triangles()
    print(ob.name, len(ob.data.loop_triangles))
unwrap(boats)
bake(boats, 512, OUT + '/barque.png', 12)
export(boats, OUT + '/barque.glb')
