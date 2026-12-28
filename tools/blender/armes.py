"""Armes du style peint. python armes.py <dossier>
Mêmes prises et longueurs que src/view/loot_view.gd : la main est à l'origine, la lame vers -z.
On les modèle debout (lame vers y), puis on les couche."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forme import *

OUT = os.path.abspath(sys.argv[1])
clear()
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
steel = matter('metal_acier', C(150, 160, 172), C(206, 212, 218), 16, (1, 1, 0.25), fine=90, grain=0.35, ao=1.0)
groove = matter('metal_gorge', C(96, 106, 120), C(136, 146, 158), 16, (1, 1, 0.25), fine=90, grain=0.35, ao=1.0)
brass = matter('metal_laiton', C(140, 98, 42), C(206, 160, 82), 26, grain=0.35, ao=1.5)
iron = matter('metal_fer', C(74, 78, 86), C(132, 136, 144), 14, grain=0.45, ao=1.5)
night = matter('metal_nuit', C(58, 60, 74), C(110, 114, 130), 16, (1, 1, 0.25), fine=90, grain=0.35, ao=1.0)
violet = matter('metal_violet', C(86, 42, 126), C(158, 92, 204), 16, (1, 1, 0.25), fine=90, grain=0.35, ao=1.0)
grip = matter('cuir', C(48, 32, 24), C(92, 60, 40), 30, grain=0.4, ao=1.5)
gem = matter('pierre', C(22, 92, 98), C(52, 150, 150), 30, ao=0.8)
ruby = matter('rubis', C(128, 16, 22), C(206, 48, 44), 30, ao=0.8)
wood = matter('bois', C(88, 56, 32), C(150, 104, 64), 22, (3, 3, 0.5), grain=0.45, ao=1.4)
bark = matter('bois_brut', C(62, 42, 28), C(122, 88, 58), 16, (3, 3, 0.6), grain=0.5, ao=1.6)
pale = matter('bois_clair', C(158, 112, 58), C(214, 164, 96), 20, (4, 4, 0.5), grain=0.4, ao=1.2)
ebony = matter('ebene', C(40, 24, 16), C(78, 48, 32), 20, (3, 3, 0.5), grain=0.4, ao=1.2)
cloth = matter('ruban', C(128, 30, 26), C(178, 54, 44), 14, weave=0.13, grain=0.35)
gut = matter('corde', C(196, 186, 160), C(226, 218, 196), 40)
black = matter('noir', C(28, 26, 34), C(52, 48, 62), 14, grain=0.4, ao=1.2)
weapons = []


def blade(low, high, wide, thick):
    """Lame à arête : large au talon, gorge jusqu'aux deux tiers, pointe en ogive."""
    verts, faces = [], []
    rows = [(low, 1.0), (low + 0.03, 0.96), (low + (high - low) * 0.62, 0.84), (high - 0.15, 0.70), (high - 0.06, 0.42)]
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


bits = [paint(blade(0.115, 1.15, 0.052, 0.0095), steel)]
for s in (-1, 1): # la gorge, sombre, au milieu de chaque plat
    bits.append(paint(box((0, 0.40, s * 0.0092), (0.0085, 0.27, 0.0016), 0.001), groove))
bits.append(paint(loft([[-0.20, 0.020, 0.018, 0, 0], [-0.10, 0.024, 0.021, 0, 0], [0.0, 0.022, 0.020, 0, 0], [0.09, 0.019, 0.018, 0, 0]], 12), grip))
for k in range(8): # lanière en spirale
    band = loft([[-0.006, 0.026, 0.024, 0, 0], [0.006, 0.026, 0.024, 0, 0]], 12)
    band.data.transform(Matrix.Translation(vec((0, -0.18 + k * 0.035, 0))) @ Euler((0, 0.22, 0)).to_matrix().to_4x4())
    bits.append(paint(band, grip))
guard = [ball((0, 0.098, 0), (0.040, 0.026, 0.026), detail=3)]
for s in (-1, 1): # quillons courbés vers la lame, bouts en goutte
    for k in range(9):
        f = k / 8
        guard.append(ball((s * (0.03 + 0.125 * f), 0.098 + 0.045 * f * f, 0), (0.019, 0.0165 - 0.004 * f, 0.0165 - 0.004 * f), detail=2))
    guard.append(ball((s * 0.166, 0.150, 0), (0.021, 0.024, 0.020), detail=2))
bits.append(paint(fuse(guard, 420, 0.005, 2), brass))
bits.append(paint(fuse([ball((0, -0.235, 0), (0.040, 0.040, 0.026)), loft([[-0.215, 0.022, 0.020, 0, 0], [-0.19, 0.024, 0.022, 0, 0]], 12)], 220, 0.005, 2), brass))
for s in (-1, 1):
    bits.append(paint(ball((0, -0.235, s * 0.022), (0.019, 0.019, 0.010), detail=2), gem))


def finish(name, bits, lay=True, angle=32):
    """Range une arme ; lay : couchée le long de -z, comme en main."""
    ob = join(bits, name)
    if lay:
        ob.data.transform(Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))))
    soft(ob, angle)
    weapons.append(ob)


def tube(low, high, r, material, seg=12, taper=1.0, belly=0.0):
    rows = [[low + (high - low) * k / 4, r * (1 + (taper - 1) * k / 4 + belly * math.sin(math.pi * k / 4)), r * (1 + (taper - 1) * k / 4 + belly * math.sin(math.pi * k / 4)), 0, 0] for k in range(5)]
    return paint(loft(rows, seg), material)


def wrap(low, high, r, material, step=0.035, tilt=0.22):
    out = [tube(low, high, r, material)]
    for k in range(int((high - low) / step)):
        ring = loft([[-0.006, r + 0.004, r + 0.004, 0, 0], [0.006, r + 0.004, r + 0.004, 0, 0]], 12)
        ring.data.transform(Matrix.Translation(vec((0, low + 0.02 + k * step, 0))) @ Euler((0, tilt, 0)).to_matrix().to_4x4())
        out.append(paint(ring, material))
    return out


def quillons(y, reach, r, rise, material, tris=300):
    out = [ball((0, y, 0), (r * 2.3, r * 1.5, r * 1.5), detail=3)]
    for s in (-1, 1):
        for k in range(9):
            f = k / 8
            out.append(ball((s * reach * f, y + rise * f * f, 0), (r * 1.1, r * (1 - 0.25 * f), r * (1 - 0.25 * f)), detail=2))
        out.append(ball((s * reach, y + rise, 0), (r * 1.25, r * 1.4, r * 1.2), detail=2))
    return paint(fuse(out, tris, 0.005, 2), material)


def knob(y, r, material, stone=None):
    out = [paint(fuse([ball((0, y, 0), (r, r, r * 0.72))], 120, 0.006, 1), material)]
    if stone:
        out += [paint(ball((0, y, s * r * 0.60), (r * 0.5, r * 0.5, r * 0.26), detail=2), stone) for s in (-1, 1)]
    return out


def fuller(low, high, wide, thick, material):
    return [paint(box((0, (low + high) / 2, s * thick), (wide, (high - low) / 2, 0.0016), 0.001), material) for s in (-1, 1)]


part_sword = bits
finish('epee', part_sword)
finish('dague', [paint(blade(0.085, 0.55, 0.040, 0.008), steel), quillons(0.075, 0.085, 0.012, -0.012, brass, 200)] + fuller(0.12, 0.34, 0.006, 0.0078, groove) + wrap(-0.10, 0.07, 0.019, grip) + knob(-0.118, 0.028, brass))
finish('epee_seigneur', [paint(blade(0.16, 1.55, 0.092, 0.014), night), quillons(0.125, 0.29, 0.024, -0.075, brass, 420), paint(ball((0, 0.13, -0.034), (0.030, 0.030, 0.014), detail=2), ruby), paint(ball((0, 0.13, 0.034), (0.030, 0.030, 0.014), detail=2), ruby)]
       + fuller(0.22, 1.20, 0.014, 0.0135, ruby) + wrap(-0.31, 0.10, 0.028, grip) + knob(-0.355, 0.058, brass, ruby))


def crescent():
    """Lame courbe : le dos en arc, une dent près de la garde."""
    verts, faces, n = [], [], 13
    for k in range(n):
        f = k / (n - 1)
        x = 0.115 * f * f - 0.02 * math.sin(f * math.pi)
        w = 0.062 * (1 - f) ** 0.55 * (1 + 0.35 * math.sin(f * math.pi)) + 0.0015
        y = 0.115 + 0.885 * f
        t = 0.010 * (1 - f * 0.8)
        verts += [(x - w * 0.8, y, 0), (x, y, t), (x + w, y, 0), (x, y, -t)]
    for k in range(n - 1):
        for j in range(4):
            l = (j + 1) % 4
            faces.append((k * 4 + j, k * 4 + l, k * 4 + 4 + l, k * 4 + 4 + j))
    faces += [(0, 1, 2, 3), tuple((n - 1) * 4 + j for j in range(4))]
    return mesh('croissant', verts, faces)


finish('lame_sangsue', [paint(crescent(), violet), quillons(0.095, 0.115, 0.016, 0.050, black, 260)] + [paint(ball((0.115 * f * f - 0.02 * math.sin(f * math.pi), 0.115 + 0.885 * f, s * 0.0085), (0.007, 0.034, 0.003), detail=1), ruby) for f in (0.12, 0.24, 0.36, 0.48, 0.60) for s in (-1, 1)]
       + wrap(-0.19, 0.08, 0.021, black) + knob(-0.225, 0.036, ruby))

# Hache : le fer d'un seul côté, vers -z avant d'être couchée.
def axe_head():
    rows = [(-0.045, 0.026, 0.66, 0.79), (-0.12, 0.020, 0.675, 0.785), (-0.22, 0.013, 0.63, 0.83), (-0.31, 0.007, 0.56, 0.90), (-0.355, 0.0012, 0.52, 0.95)]
    verts, faces = [], []
    for z, t, a, b in rows:
        m = (a + b) / 2
        verts += [(-t, a, z), (t, a, z), (t * 1.2, m, z), (t, b, z), (-t, b, z), (-t * 1.2, m, z)]
    for k in range(len(rows) - 1):
        for j in range(6):
            l = (j + 1) % 6
            faces.append((k * 6 + j, k * 6 + l, k * 6 + 6 + l, k * 6 + 6 + j))
    n = (len(rows) - 1) * 6
    faces += [tuple(range(6)), tuple(n + j for j in range(6))]
    return mesh('fer', verts, faces)


finish('hache', [paint(axe_head(), steel), tube(-0.20, 0.86, 0.022, wood, 12, 1.05, 0.12), paint(fuse([box((0, 0.725, 0.006), (0.036, 0.072, 0.046), 0.014), box((0, 0.725, 0.075), (0.022, 0.040, 0.045), 0.010)], 150, 0.007, 1), iron),
                 paint(box((0, 0.725, -0.115), (0.0215, 0.030, 0.018), 0.004), brass)] + wrap(-0.16, 0.08, 0.026, grip, 0.030) + [paint(ball((0, -0.20, 0), (0.032, 0.024, 0.032), detail=2), wood)])
fins = []
for k in range(6):
    a = math.tau * k / 6
    fin = loft([[0.735, 0.014, 0.007, 0.050, 0], [0.80, 0.050, 0.010, 0.095, 0], [0.86, 0.052, 0.010, 0.100, 0], [0.93, 0.014, 0.007, 0.050, 0]], 6)
    fin.data.transform(Matrix.Rotation(a, 4, 'Z'))
    fins.append(paint(fin, steel))
finish('masse', fins + [tube(-0.18, 0.72, 0.021, wood, 12, 1.05), paint(fuse([ball((0, 0.83, 0), (0.062, 0.115, 0.062))], 160, 0.008, 1), iron), paint(loft([[0.93, 0.030, 0.030, 0, 0], [1.04, 0.002, 0.002, 0, 0]], 8), steel),
                        paint(loft([[0.685, 0.030, 0.030, 0, 0], [0.70, 0.036, 0.036, 0, 0], [0.725, 0.036, 0.036, 0, 0], [0.74, 0.030, 0.030, 0, 0]], 12), brass)] + wrap(-0.15, 0.07, 0.025, grip, 0.030) + knob(-0.195, 0.030, iron))
tails = [spike((s * 0.02, 1.46, 0.02), (s * 0.075, 1.24 - 0.03 * s, 0.035), 0.022, 5) for s in (-1, 1)]
finish('lance', [paint(blade(1.56, 2.0, 0.058, 0.013), steel), tube(-0.78, 1.52, 0.020, wood, 12, 0.92), paint(loft([[1.46, 0.024, 0.024, 0, 0], [1.50, 0.032, 0.032, 0, 0], [1.60, 0.020, 0.016, 0, 0]], 12), iron),
                 paint(loft([[1.40, 0.026, 0.026, 0, 0], [1.46, 0.030, 0.030, 0, 0]], 12), cloth), paint(join(tails, 'rubans'), cloth), paint(loft([[-0.80, 0.008, 0.008, 0, 0], [-0.74, 0.026, 0.026, 0, 0], [-0.70, 0.024, 0.024, 0, 0]], 10), iron)] + wrap(-0.12, 0.14, 0.024, grip, 0.034))
gnarl = fuse([loft([[0.45, 0.070, 0.070, 0, 0], [0.80, 0.115, 0.110, 0.015, 0], [1.15, 0.165, 0.155, -0.01, 0.01], [1.42, 0.165, 0.160, 0, 0], [1.50, 0.09, 0.09, 0, 0]], 16),
              ball((0.10, 0.95, 0.04), (0.075, 0.09, 0.07)), ball((-0.11, 1.22, -0.05), (0.085, 0.08, 0.08)), ball((0.06, 1.33, -0.09), (0.08, 0.08, 0.07))], 420, 0.018, 1)
thorns = [spike((math.cos(a) * 0.12, y, math.sin(a) * 0.12), (math.cos(a) * 0.27, y + 0.03, math.sin(a) * 0.27), 0.028, 6) for y, o in ((0.88, 0.3), (1.13, 1.0), (1.36, 0.0)) for a in [o + math.tau * k / 5 for k in range(5)]]
finish('massue_troll', [paint(gnarl, bark), tube(-0.25, 0.52, 0.046, bark, 12, 1.3), paint(join(thorns, 'pointes'), iron)] + [paint(loft([[y - 0.022, r, r, 0, 0], [y + 0.022, r, r, 0, 0]], 16), iron) for y, r in ((0.66, 0.108), (1.02, 0.158))] + wrap(-0.20, 0.22, 0.054, grip, 0.045))

# Arc : les branches ; la corde est dessinée par le jeu (loot_view.gd), qui la tire.
def limb(points, r0, r1, material, flat=1.0):
    out = []
    for a, b in zip(points, points[1:]):
        for k in range(5):
            f = k / 5
            p = tuple(a[i] + (b[i] - a[i]) * f for i in range(3))
            r = r0 + (r1 - r0) * abs(p[1]) / 0.75 if flat == 1.0 else r0 + (r1 - r0) * abs(p[0]) / 0.42
            out.append(ball(p, (r, 0.030, r * 0.7) if flat == 1.0 else (0.03, r, r), detail=2))
    return paint(fuse(out, 340, 0.007, 2), material)


curve = [(0, y, 0.30 * (abs(y) / 0.75) ** 1.7 - (0.0 if abs(y) > 0.1 else 0.0)) for y in (-0.75, -0.62, -0.45, -0.28, -0.12, 0.0, 0.12, 0.28, 0.45, 0.62, 0.75)]
finish('arc', [limb(curve, 0.026, 0.013, wood)] + wrap(-0.085, 0.085, 0.027, grip, 0.026) + [paint(loft([[y - 0.012, 0.022, 0.022, 0, z], [y + 0.012, 0.022, 0.022, 0, z]], 10), brass) for y, z in ((-0.33, 0.074), (0.33, 0.074))] + [paint(ball((0, s * 0.75, 0.30), (0.016, 0.024, 0.016), detail=2), pale) for s in (-1, 1)])
prod = [(x, 0.03, -0.60 + 0.18 * (abs(x) / 0.42) ** 1.6) for x in (-0.42, -0.30, -0.18, -0.06, 0.06, 0.18, 0.30, 0.42)]
stock = [paint(fuse([box((0, 0.028, -0.30), (0.030, 0.030, 0.32), 0.012), box((0, 0.010, 0.05), (0.034, 0.048, 0.085), 0.018), box((0, -0.045, -0.02), (0.018, 0.035, 0.03), 0.010)], 260, 0.009, 1), wood)]
finish('arbalete', stock + [limb(prod, 0.024, 0.013, iron, 0.0), paint(box((0, 0.062, -0.38), (0.006, 0.004, 0.24), 0.002), groove), paint(box((0, 0.045, -0.565), (0.040, 0.030, 0.026), 0.008), brass), paint(box((0, 0.066, -0.19), (0.016, 0.014, 0.018), 0.005), brass),
                            paint(join([ridge_ for ridge_ in [box((0, -0.020, -0.12), (0.005, 0.030, 0.006), 0.002)]], 'detente'), iron)])
back = fuse([ball((0, 0.735, -0.010), (0.205, 0.285, 0.125)), loft([[0.42, 0.045, 0.030, 0, -0.012], [0.56, 0.12, 0.07, 0, -0.012]], 14)], 360, 0.012, 2, cut=box((0, 0.7, 0.32), (0.5, 0.6, 0.30), 0))
table = loft([[-0.004, 0.196, 0.274, 0, 0], [0.004, 0.196, 0.274, 0, 0]], 28)
table.data.transform(Matrix.Translation(vec((0, 0.735, 0.022))) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
rose = loft([[-0.003, 0.058, 0.058, 0, 0], [0.003, 0.058, 0.058, 0, 0]], 18)
rose.data.transform(Matrix.Translation(vec((0, 0.66, 0.027))) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
head = box((0, -0.105, -0.075), (0.030, 0.100, 0.014), 0.008, (0.85, 0, 0))
lute = [paint(back, wood), paint(table, pale), paint(rose, ebony), paint(box((0, 0.20, 0.004), (0.028, 0.265, 0.016), 0.010), ebony), paint(head, ebony), paint(box((0, 0.845, 0.034), (0.075, 0.012, 0.010), 0.004), ebony)]
lute += [paint(box((x, 0.39, 0.040), (0.0016, 0.455, 0.0016), 0), gut) for x in (-0.018, -0.006, 0.006, 0.018)] + [paint(box((0, -0.075 - 0.028 * k, -0.040 - 0.032 * k), (0.060, 0.007, 0.007), 0.003), pale) for k in range(4)]
finish('luth', lute)

# Marteau de guerre : long manche, tête carrée d'un côté (vers -z), bec de l'autre.
finish('marteau', [tube(-0.42, 0.98, 0.025, wood, 12, 1.08), paint(fuse([box((0, 0.92, -0.02), (0.060, 0.078, 0.105), 0.016), box((0, 0.92, -0.135), (0.072, 0.092, 0.030), 0.012)], 200, 0.008, 1), iron),
                   paint(spike((0, 0.92, 0.07), (0, 0.885, 0.26), 0.038, 6), iron), paint(spike((0, 0.98, 0), (0, 1.11, 0), 0.026, 6), steel),
                   paint(loft([[0.81, 0.033, 0.033, 0, 0], [0.845, 0.040, 0.040, 0, 0]], 12), brass)] + wrap(-0.36, 0.12, 0.030, grip, 0.034) + knob(-0.44, 0.040, iron))


def halberd_axe():
    """Fer de hallebarde : un croissant évasé vers -z, à la hauteur du haut de la hampe."""
    rows = [(-0.020, 0.018, 1.36, 1.56), (-0.10, 0.013, 1.37, 1.55), (-0.18, 0.008, 1.31, 1.61), (-0.245, 0.0012, 1.25, 1.67)]
    verts, faces = [], []
    for z, t, a, b in rows:
        m = (a + b) / 2
        verts += [(-t, a, z), (t, a, z), (t * 1.2, m, z), (t, b, z), (-t, b, z), (-t * 1.2, m, z)]
    for k in range(len(rows) - 1):
        for j in range(6):
            l = (j + 1) % 6
            faces.append((k * 6 + j, k * 6 + l, k * 6 + 6 + l, k * 6 + 6 + j))
    n = (len(rows) - 1) * 6
    faces += [tuple(range(6)), tuple(n + j for j in range(6))]
    return mesh('fer_hallebarde', verts, faces)


finish('hallebarde', [paint(halberd_axe(), steel), tube(-0.78, 1.58, 0.021, wood, 12, 0.94), paint(blade(1.60, 2.02, 0.040, 0.011), steel),
                      paint(spike((0, 1.46, 0.02), (0, 1.50, 0.19), 0.026, 6), iron), paint(loft([[1.30, 0.028, 0.028, 0, 0], [1.36, 0.033, 0.033, 0, 0]], 12), brass),
                      paint(loft([[1.56, 0.026, 0.026, 0, 0], [1.63, 0.020, 0.016, 0, 0]], 12), iron), paint(loft([[-0.80, 0.008, 0.008, 0, 0], [-0.74, 0.026, 0.026, 0, 0], [-0.70, 0.024, 0.024, 0, 0]], 10), iron)] + wrap(-0.12, 0.14, 0.025, grip, 0.034))


def cutlass():
    """Sabre d'abordage : lame courte, large vers la pointe, à peine courbée."""
    verts, faces, n = [], [], 11
    for k in range(n):
        f = k / (n - 1)
        x = 0.075 * f * f
        w = 0.040 + 0.020 * f if f < 0.8 else 0.056 * (1 - f) / 0.2 + 0.0015
        y = 0.10 + 0.72 * f
        t = 0.010 * (1 - f * 0.7)
        verts += [(x - w * 0.8, y, 0), (x, y, t), (x + w, y, 0), (x, y, -t)]
    for k in range(n - 1):
        for j in range(4):
            l = (j + 1) % 4
            faces.append((k * 4 + j, k * 4 + l, k * 4 + 4 + l, k * 4 + 4 + j))
    faces += [(0, 1, 2, 3), tuple((n - 1) * 4 + j for j in range(4))]
    return mesh('sabre', verts, faces)


basket = [ball((0.052 * math.sin(a), -0.135 + 0.215 * a / math.pi, 0), (0.011, 0.016, 0.016), detail=1) for a in [math.pi * k / 12 for k in range(13)]]
finish('sabre', [paint(cutlass(), steel), quillons(0.085, 0.075, 0.015, 0.0, brass, 160), paint(fuse(basket, 140, 0.006, 1), brass)] + wrap(-0.12, 0.07, 0.020, grip) + knob(-0.145, 0.028, brass))

# Longue-vue : trois tubes de laiton emboîtés, poignée gainée de cuir, lentilles sombres.
finish('longue_vue', [tube(-0.14, 0.07, 0.031, grip, 14), tube(0.07, 0.21, 0.025, brass, 14), tube(0.21, 0.34, 0.019, brass, 14),
                      paint(ball((0, 0.342, 0), (0.017, 0.008, 0.017), detail=2), black), paint(ball((0, -0.145, 0), (0.022, 0.008, 0.022), detail=2), black)]
       + [paint(loft([[y - 0.010, r, r, 0, 0], [y + 0.010, r, r, 0, 0]], 14), brass) for y, r in ((-0.13, 0.035), (0.07, 0.035), (0.21, 0.029), (0.335, 0.023))])

# --- Boucliers : debout, face vers -z ---
def plate(outline, bulge, thick, material, grow=1.0):
    """Plaque bombée ; outline : contour (x, y), centre à l'origine."""
    n = len(outline)
    rings = [(1.0, 0.0), (0.66, 0.55), (0.30, 0.9)]
    verts = [(x * g * grow, y * g * grow, -bulge * h) for g, h in rings for x, y in outline] + [(0, 0, -bulge)]
    verts += [(x, y, z + thick) for x, y, z in verts]
    half = len(verts) // 2
    faces = []
    for r in range(len(rings) - 1):
        for k in range(n):
            l = (k + 1) % n
            f = (r * n + k, r * n + l, r * n + n + l, r * n + n + k)
            faces += [f, tuple(half + i for i in reversed(f))]
    c = (len(rings) - 1) * n
    for k in range(n):
        l = (k + 1) % n
        faces += [(c + k, c + l, half - 1), (half + c + l, half + c + k, 2 * half - 1), (k, l, half + l, half + k)]
    return paint(mesh('plaque', verts, faces), material)


def border(outline, r, material, grow=1.0):
    pts = [(x * grow, y * grow, 0) for x, y in outline]
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        out += [ball(tuple(a[i] + (b[i] - a[i]) * f / 3 for i in range(3)), (r, r, r * 1.1), detail=1) for f in range(3)]
    return paint(fuse(out, 420, 0.010, 1), material)


disc = [(math.cos(math.tau * k / 24) * 0.33, math.sin(math.tau * k / 24) * 0.33) for k in range(24)]
seams = [paint(box((x, 0, -0.036 + abs(x) * 0.09), (0.0035, math.sqrt(0.32 ** 2 - x * x) * 0.93, 0.010), 0.001), ebony) for x in (-0.2, -0.1, 0.0, 0.1, 0.2)]
finish('bouclier_1', [plate(disc, 0.045, 0.022, wood), border(disc, 0.017, grip), paint(fuse([ball((0, 0, -0.045), (0.085, 0.085, 0.050))], 160, 0.009, 1), iron)] + seams + [paint(ball((math.cos(a) * 0.30, math.sin(a) * 0.30, -0.018), (0.011, 0.011, 0.007), detail=1), iron) for a in [math.tau * k / 10 for k in range(10)]], False, 45)
half = [(0.0, 0.375), (0.16, 0.355), (0.32, 0.375), (0.335, 0.20), (0.325, 0.02), (0.27, -0.16), (0.17, -0.31), (0.0, -0.45)]
heater = half + [(-x, y) for x, y in half[-2:0:-1]]
for level, field, edge, mark in ((2, steel, iron, brass), (3, black, iron, violet)):
    g = 1.0 if level == 2 else 1.10
    cross = [paint(box((0, -0.02, -0.062), (0.026, 0.27, 0.010), 0.005), mark), paint(box((0, 0.085, -0.058), (0.185, 0.026, 0.010), 0.005), mark), paint(ball((0, 0.085, -0.072), (0.050, 0.050, 0.020), detail=2), mark)]
    extra = [paint(spike((s * 0.33, 0.38, 0), (s * 0.40, 0.50, -0.02), 0.030, 6), iron) for s in (-1, 1)] if level == 3 else []
    finish('bouclier_%d' % level, [plate(heater, 0.055, 0.020, field, g), border(heater, 0.017, edge, g)] + cross + extra, False, 45)

total = 0
for ob in weapons:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
unwrap(weapons)
bake(weapons, 1024, OUT + '/armes.png')
export(weapons, OUT + '/armes.glb')
