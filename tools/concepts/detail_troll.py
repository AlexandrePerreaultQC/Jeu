"""Trolls détaillés : le modèle du jeu (tools/blender/monstres.py), avec des détails en plus,
peint par le même procédé. python detail_troll.py <dépôt du jeu> <variante> <dossier>
Écrit <dossier>/monstres.glb et monstres.png (les seules pièces du troll), que graver.gd range."""
import math, os, random, sys

GAME, VARIANT, DEST = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, os.path.join(GAME, 'tools/blender'))
source = open(os.path.join(GAME, 'tools/blender/monstres.py'), encoding='utf-8').read()
head, rest = source.split('# --- Troll', 1)
body = '# --- Troll' + rest.split('# --- Sorcier', 1)[0]
sys.argv = ['monstres.py', DEST]
g = {'__file__': os.path.join(GAME, 'tools/blender/monstres.py'), '__name__': 'monstres'}
exec(head, g)
C, matter = g['C'], g['matter']
ball, box, spike, chain, loft, fuse, paint, join, mix = (g[k] for k in ('ball', 'box', 'spike', 'chain', 'loft', 'fuse', 'paint', 'join', 'mix'))

# Couleurs de peau de chaque variante : (creux, reflets)
SKINS = {'moussu': ((66, 88, 58), (128, 150, 100)), 'cristal': ((58, 74, 96), (124, 148, 170)), 'crane': ((110, 76, 52), (178, 138, 100))}
low, high = SKINS[VARIANT]
g['hide'] = matter('ecaille_troll', C(*low), C(*high), 9, fine=60, grain=0.5, ao=2.0, belly=(0.80, 1.15, 1.10))
g['rough'] = matter('cuir_troll', C(*low), C(high[0] + 6, high[1] + 4, high[2] + 4), 10, fine=60, grain=0.5, ao=2.0)
parts = {}
g['part'] = lambda name, pieces, angle=60: parts.__setitem__(name, (pieces, angle))
exec(body, g)
rough, moss, cap, pelt, rope, bone, stone, dark, leather, edge, iron = (g[k] for k in ('rough', 'moss', 'cap', 'pelt', 'rope', 'bone', 'stone', 'dark', 'leather', 'edge', 'iron'))
wart = matter('verrue', C(*[v * 3 // 4 for v in low]), C(*[v * 4 // 5 for v in high]), 40, grain=0.4, ao=1.4)
scar = matter('cicatrice', C(150, 110, 96), C(194, 156, 136), 40, ao=1.0)
brass = matter('metal_bronze', C(130, 92, 40), C(206, 160, 80), 30, grain=0.4, ao=1.4)
red = matter('peinture_rouge', C(120, 28, 20), C(176, 52, 34), 30, ao=1.2)
leaf = matter('feuille', C(58, 96, 30), C(132, 166, 62), 40, grain=0.5, ao=1.2)
frost = matter('lueur_givre', C(150, 220, 245), C(226, 250, 255), 24, ao=0.1)
glow_c = {'moussu': g['gold_eye'], 'cristal': g['cyan'], 'crane': g['ember']}[VARIANT]
random.seed(11)
R = random.uniform


def tube(a, b, r0, r1, m, tris=60):
    return paint(fuse(chain([[*a, r0, r0, r0], [*b, r1, r1, r1]], 14, 1), tris, 0.007, 0), m)


def path(points, r, m):
    return [tube(a, b, r, r, m) for a, b in zip(points, points[1:])]


def dot(at, r, m, detail=1):
    return paint(ball(at, (r, r, r), detail=detail), m)


def thorn(a, b, r, m, seg=6):
    return paint(spike(a, b, r, seg), m)


def skull(x, y, z, s):
    out = [paint(fuse([ball((x, y, z), (s, s * 0.95, s * 0.8)), ball((x, y - s * 0.75, z - s * 0.1), (s * 0.62, s * 0.55, s * 0.55))], 140, 0.008, 1), bone)]
    out += [dot((x + k * s * 0.38, y - s * 0.05, z - s * 0.78), s * 0.26, dark) for k in (-1, 1)]
    out.append(dot((x, y - s * 0.42, z - s * 0.74), s * 0.11, dark))
    out += [thorn((x + k * s * 0.18, y - s * 1.05, z - s * 0.55), (x + k * s * 0.18, y - s * 1.45, z - s * 0.6), s * 0.11, bone, 4) for k in (-1.5, -0.5, 0.5, 1.5)]
    return out


def crystal(at, to, r, m):
    d = [to[i] - at[i] for i in range(3)]
    out = [thorn(at, to, r, m, 5)]
    for k in (-1, 1):
        out.append(thorn((at[0] + k * r, at[1], at[2]), (at[0] + d[0] * 0.55 + k * r * 2.6, at[1] + d[1] * 0.55, at[2] + d[2] * 0.55), r * 0.62, m, 5))
    return out


def on(cx, cy, cz, rx, ry, rz, a, b):
    """Point à la surface d'un ellipsoïde : a autour de la verticale (0 = devant), b en hauteur."""
    return (cx + rx * math.sin(a) * math.cos(b), cy + ry * math.sin(b), cz - rz * math.cos(a) * math.cos(b))


# --- Tête ---------------------------------------------------------------
t = []
for s in (-1, 1):
    # crocs du bas, oreilles percées, rides du front, narines, poils du menton
    t += [thorn((s * x, 1.452, -0.395), (s * (x + 0.006), 1.492, -0.418), 0.012, bone, 5) for x in (0.035, 0.072)]
    t.append(dot((s * 0.030, 1.588, -0.478), 0.014, dark))
    for k in range(3):
        t += path([(s * 0.02, 1.715 + 0.028 * k, -0.345 + 0.028 * k), (s * 0.085, 1.722 + 0.028 * k, -0.340 + 0.028 * k), (s * 0.140, 1.700 + 0.026 * k, -0.300 + 0.030 * k)], 0.008, rough)
    for k, (x, y, z) in enumerate(((0.300, 1.585, -0.070), (0.350, 1.555, -0.045))):
        ring = [(s * (x + 0.006 * math.sin(a)), y - 0.030 + 0.030 * math.cos(a), z + 0.030 * math.sin(a) - 0.02) for a in [math.tau * i / 9 for i in range(10)]]
        t += path(ring, 0.007, brass)
    t.append(thorn((s * 0.10, 1.76, -0.24), (s * 0.17, 1.86, -0.25), 0.035, bone))
t += [thorn((x, 1.43, -0.34 - R(0, 0.03)), (x * 1.15, 1.32 - R(0, 0.06), -0.36), 0.016, pelt, 4) for x in [R(-0.13, 0.13) for _ in range(34)]]
# --- Verrues, cicatrices, échine ----------------------------------------
for _ in range(150):
    s = random.choice((-1, 1))
    t.append(dot(on(s * 0.40, 1.39, 0.03, 0.20, 0.17, 0.21, R(0.2, 2.9) * s, R(-0.2, 1.3)), R(0.010, 0.022), wart))
for _ in range(90):
    t.append(dot(on(0, 1.24, 0.07, 0.455, 0.315, 0.31, R(1.5, 4.8), R(-0.6, 0.9)), R(0.010, 0.022), wart))
for x0, y0, x1, y1 in ((-0.27, 1.30, -0.13, 1.14), (-0.23, 1.33, -0.10, 1.17), (-0.18, 1.34, -0.07, 1.21), (0.12, 1.06, 0.25, 0.99)):
    line = [(mix((x0, y0, 0), (x1, y1, 0), k / 3)[0], mix((x0, y0, 0), (x1, y1, 0), k / 3)[1], -0.335 if y0 > 1.1 else -0.425) for k in range(4)]
    t += path(line, 0.009, scar)
    t += [tube((p[0] - 0.015, p[1] - 0.015, p[2] - 0.004), (p[0] + 0.015, p[1] + 0.015, p[2] - 0.004), 0.005, 0.005, leather, 30) for p in line[1:3]]
t += [thorn((0, y, z), (0, y + 0.075, z + 0.095), 0.034, bone) for y, z in ((1.58, 0.24), (1.48, 0.34), (1.36, 0.38), (1.22, 0.37), (1.08, 0.33), (0.96, 0.29))]
# --- Bandoulière, amulette runique, rivets ------------------------------
strap = [(-0.40, 1.56, -0.12), (-0.30, 1.45, -0.27), (-0.12, 1.30, -0.355), (0.08, 1.15, -0.405), (0.24, 1.02, -0.40), (0.38, 0.91, -0.30)]
t += path(strap, 0.028, leather)
t += [dot((p[0], p[1], p[2] - 0.028), 0.012, brass) for p in strap] + [dot((mix(a, b, 0.5)[0], mix(a, b, 0.5)[1], mix(a, b, 0.5)[2] - 0.028), 0.009, brass) for a, b in zip(strap, strap[1:])]
amulet = (-0.04, 1.235, -0.42)
t.append(paint(fuse([ball(amulet, (0.068, 0.080, 0.028))], 90, 0.008, 1), stone))
t += [tube((amulet[0] + ax, amulet[1] + ay, amulet[2] - 0.032), (amulet[0] + bx, amulet[1] + by, amulet[2] - 0.032), 0.008, 0.008, glow_c, 30)
      for ax, ay, bx, by in ((0, -0.045, 0, 0.045), (0, 0.045, 0.028, 0.018), (0, 0.008, -0.028, -0.020))]
# --- Ceinture : boucle, sacoches, crânes, cordes, coutures du pagne -----
t += [paint(box((0.14, 0.865, -0.368), (0.055, 0.045, 0.012), 0.008), brass), paint(box((0.14, 0.865, -0.382), (0.026, 0.020, 0.008), 0.003), leather)]
for a, s in ((-1.05, 0.085), (1.25, 0.072), (2.3, 0.08)):
    x, y, z = on(0, 0.80, 0, 0.445, 0.01, 0.385, a, 0)
    t += [paint(fuse([ball((x, y - 0.01, z), (s, s * 1.05, s * 0.75))], 120, 0.008, 1), leather), paint(box((x * 1.02, y + s * 0.45, z * 1.06), (s * 0.85, s * 0.35, s * 0.25), 0.01), rope), dot((x * 1.08, y + s * 0.2, z * 1.14), 0.014, brass)]
for a in (-0.62, 0.72):
    x, y, z = on(0, 0.75, 0, 0.44, 0.01, 0.39, a, 0)
    t += path([(x, 0.87, z), (x * 1.03, 0.80, z * 1.04)], 0.008, rope) + skull(x * 1.04, y, z * 1.06, 0.052)
for k in range(26):
    a = math.tau * (k + 0.5) / 26
    t.append(thorn((0.425 * math.cos(a), 0.84, 0.37 * math.sin(a)), (0.45 * math.cos(a), 0.66 - 0.03 * (k % 2), 0.395 * math.sin(a)), 0.045, leather if k % 3 else rope, 4))
    t.append(dot((0.437 * math.cos(a), 0.865, 0.378 * math.sin(a)), 0.012, bone))

# --- Bras (repère : l'épaule à l'origine, la main vers le bas) -----------
a = []
for _ in range(70):
    a.append(dot(on(0, -0.20, 0, 0.142, 0.19, 0.156, R(0, math.tau), R(-0.9, 1.0)), R(0.008, 0.018), wart))
for k in range(5):
    y = -0.44 - 0.035 * k
    r = 0.118 + 0.022 * k / 4
    a.append(paint(loft([[y - 0.012, r, r * 1.06, 0, -0.010], [y + 0.012, r, r * 1.06, 0, -0.010]], 18), rope if k % 2 else leather))
a += [thorn(on(0, -0.62, -0.016, 0.142, 0.01, 0.146, ang, 0), on(0, -0.62, -0.016, 0.215, 0.01, 0.22, ang, 0), 0.022, edge) for ang in [math.tau * k / 8 for k in range(8)]]
a += [thorn((x, -0.78, -0.13), (x * 1.15, -0.77, -0.19), 0.022, bone, 5) for x in (-0.07, 0.0, 0.07)]
a += path([(0.10, -0.02, -0.12), (0.06, -0.16, -0.155), (0.10, -0.27, -0.12)], 0.009, scar)

# --- Jambes -------------------------------------------------------------
j = []
for _ in range(40):
    j.append(dot(on(0, -0.22, -0.02, 0.152, 0.17, 0.162, R(0, math.tau), R(-0.8, 0.8)), R(0.008, 0.017), wart))
j.append(paint(fuse([ball((0, -0.32, -0.165), (0.082, 0.095, 0.045)), ball((0, -0.27, -0.16), (0.055, 0.045, 0.04))], 150, 0.009, 1), bone))
j += [thorn((0, -0.31, -0.20), (0, -0.28, -0.29), 0.030, bone)]
for y in (-0.25, -0.40):
    j.append(paint(loft([[y - 0.014, 0.142, 0.150, 0, -0.025], [y + 0.014, 0.142, 0.150, 0, -0.025]], 18), leather))
for k in range(4):
    y = -0.50 - 0.028 * k
    j.append(paint(loft([[y - 0.010, 0.128, 0.136, 0, 0.006], [y + 0.010, 0.128, 0.136, 0, 0.006]], 18), rope if k % 2 else leather))

# --- Ce qui distingue les trois variantes -------------------------------
if VARIANT == 'moussu':
    for _ in range(260):
        p = on(0, 1.30, 0.07, 0.47, 0.30, 0.34, R(1.6, 4.7), R(-0.1, 1.35))
        t.append(dot(p, R(0.022, 0.05), moss))
    for _ in range(110):
        p = on(0, 1.27, 0.08, 0.48, 0.30, 0.34, R(1.3, 5.0), R(-0.2, 0.5))
        t.append(thorn(p, (p[0] * 1.03, p[1] - R(0.09, 0.24), p[2] * 1.05), R(0.014, 0.026), moss, 4))
    for start, sway in ((-0.34, 1), (0.30, -1), (0.05, 1)):
        vine = [(start + 0.07 * math.sin(k * 1.7) * sway, 1.55 - 0.11 * k, 0.30 + 0.09 * math.sin(k / 5 * math.pi)) for k in range(7)]
        t += path(vine, 0.012, leaf)
        t += [paint(ball((p[0] + R(-0.04, 0.04), p[1], p[2] + 0.025), (0.035, 0.016, 0.022), (R(-1, 1), R(-1, 1), 0)), leaf) for p in vine for _ in range(3)]
    t += path([(0.33, 1.52, 0.20), (0.40, 1.74, 0.24), (0.37, 1.94, 0.22)], 0.022, pelt)
    t += path([(0.40, 1.74, 0.24), (0.52, 1.84, 0.20)], 0.012, pelt)
    t += [paint(ball((x + R(-0.07, 0.07), y + R(-0.04, 0.06), z + R(-0.05, 0.05)), (0.036, 0.014, 0.022), (R(-1, 1), R(-1, 1), R(-1, 1))), leaf) for x, y, z in ((0.37, 1.95, 0.22), (0.52, 1.85, 0.20)) for _ in range(22)]
    for x, y, z, r in ((-0.48, 1.58, 0.00, 0.075), (-0.54, 1.53, -0.07, 0.048), (-0.36, 1.62, 0.11, 0.055), (0.47, 1.55, -0.04, 0.050), (-0.22, 1.58, 0.24, 0.040), (0.02, 1.62, 0.22, 0.045)):
        t += [paint(loft([[y - 0.04, r * 0.3, r * 0.3, x, z], [y + r * 0.9, r * 0.24, r * 0.24, x, z]], 8), bone), paint(ball((x, y + r, z), (r, r * 0.55, r), detail=3), cap)]
        t += [dot((x + r * 0.62 * math.cos(k * 1.3), y + r * 1.38, z + r * 0.62 * math.sin(k * 1.3)), r * 0.13, bone) for k in range(5)]
    t += [dot((R(-0.6, 0.6), R(1.5, 2.0), R(-0.2, 0.4)), 0.012, glow_c) for _ in range(9)]
    a += [dot(on(0, 0.03, 0.0, 0.17, 0.14, 0.17, R(0, math.tau), R(0.2, 1.4)), R(0.022, 0.045), moss) for _ in range(60)]
elif VARIANT == 'cristal':
    for x, y, z, dx, dy, dz, r in ((0.10, 1.55, 0.24, 0.06, 0.34, 0.16, 0.062), (-0.18, 1.52, 0.26, -0.12, 0.30, 0.20, 0.052), (0.34, 1.50, 0.14, 0.22, 0.28, 0.08, 0.050),
                                   (-0.42, 1.52, 0.08, -0.20, 0.32, 0.04, 0.060), (0.0, 1.34, 0.36, 0.0, 0.14, 0.26, 0.045), (0.22, 1.22, 0.34, 0.14, 0.08, 0.20, 0.038), (-0.25, 1.20, 0.33, -0.15, 0.10, 0.18, 0.040)):
        t += crystal((x, y, z), (x + dx, y + dy, z + dz), r, g['cyan'])
    t += [thorn((x, 1.43 - R(0, 0.02), -0.36), (x * 1.2, 1.30 - R(0, 0.10), -0.39), R(0.012, 0.022), frost, 5) for x in [-0.12 + 0.024 * k for k in range(11)]]
    for pts in ([(-0.34, 1.05, -0.29), (-0.25, 1.10, -0.37), (-0.27, 1.19, -0.36), (-0.18, 1.25, -0.375)], [(0.30, 1.38, -0.27), (0.24, 1.29, -0.33), (0.29, 1.21, -0.33), (0.20, 1.12, -0.39)]):
        t += path(pts, 0.010, g['cyan'])
    a += crystal((0.09, -0.46, 0.06), (0.24, -0.34, 0.18), 0.032, g['cyan']) + crystal((0.02, -0.52, 0.10), (0.06, -0.44, 0.27), 0.028, g['cyan']) + crystal((0.02, 0.09, 0.02), (0.08, 0.32, 0.06), 0.048, g['cyan'])
    a += path([(-0.02, -0.06, -0.155), (-0.06, -0.14, -0.160), (0.0, -0.22, -0.150), (-0.04, -0.30, -0.125)], 0.008, g['cyan'])
    j += crystal((0.11, -0.22, 0.04), (0.24, -0.12, 0.09), 0.028, g['cyan'])
else:
    for k in range(13):
        q = -0.7 + k * 0.20
        base = (0, 1.62 + 0.20 * math.cos(q), -0.15 + 0.20 * math.sin(q))
        t.append(thorn(base, (0, base[1] + 0.16 * math.cos(q), base[2] + 0.16 * math.sin(q)), 0.038, red))
    for s in (-1, 1):
        for k in range(3):
            t += path([(s * (0.09 + 0.02 * k), 1.60 - 0.028 * k, -0.375), (s * (0.17 + 0.012 * k), 1.575 - 0.035 * k, -0.31)], 0.010, red)
        t += path([(s * 0.34, 1.34, -0.215), (s * 0.20, 1.24, -0.325), (s * 0.30, 1.16, -0.27)], 0.014, red)
        t += skull(s * 0.47, 1.57, -0.04, 0.085)
        t += [thorn((s * 0.47, 1.62, 0.0), (s * 0.66, 1.76, 0.02), 0.035, bone)]
    necklace = [(0.25 * math.sin(a_), 1.40 - 0.10 * math.cos(a_), -0.24 - 0.14 * math.cos(a_)) for a_ in [-1.5 + 3.0 * k / 14 for k in range(15)]]
    t += path(necklace, 0.010, rope) + [thorn(p, (p[0] * 1.05, p[1] - 0.085, p[2] - 0.02), 0.018, bone, 5) for p in necklace[1:-1]]
    for k in range(150):
        p = on(0, 1.38, 0.10, 0.50, 0.20, 0.34, R(1.4, 4.9), R(-0.2, 1.1))
        t.append(thorn(p, (p[0] * 1.06, p[1] - R(0.05, 0.13), p[2] + 0.07), R(0.018, 0.030), pelt, 4))
    for k in range(9):
        p = (-0.34 + 0.085 * k, 0.99 - 0.10 * math.sin(k / 8 * math.pi), -0.40 - 0.03 * math.sin(k / 8 * math.pi))
        ring = [(p[0] + 0.034 * math.cos(a_) * (1 if k % 2 else 0.25), p[1] + 0.028 * math.sin(a_), p[2] + 0.034 * math.cos(a_) * (0.25 if k % 2 else 1)) for a_ in [math.tau * i / 8 for i in range(9)]]
        t += path(ring, 0.009, iron)
    a += skull(0.02, 0.09, -0.05, 0.075)
    for y in (-0.10, -0.17):
        a.append(paint(loft([[y - 0.012, 0.146, 0.166, 0, 0], [y + 0.012, 0.146, 0.166, 0, 0]], 20), red))

for name, extra in (('troll_corps', t), ('troll_bras', a), ('troll_jambe', j)):
    pieces, angle = parts[name]
    part_ob = join(pieces + extra, name)
    g['soft'](part_ob, angle)
    g['monsters'].append(part_ob)
obs = g['monsters']
for ob in obs:
    ob.data.calc_loop_triangles()
    print('TRIANGLES', ob.name, len(ob.data.loop_triangles))
g['unwrap'](obs)
g['bake'](obs, 2048, DEST + '/monstres.png', 10)
g['export'](obs, DEST + '/monstres.glb')
