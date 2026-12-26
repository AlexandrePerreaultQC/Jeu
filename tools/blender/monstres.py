"""Les monstres : troll, sorcier, chevalier maudit (boss_view.gd), chauves-souris et araignées
des grottes (cave_beast_view.gd). python monstres.py <dossier>
Une pièce par os, dans le repère de son articulation. Matières « lueur… » : elles brillent."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *

OUT = os.path.abspath(sys.argv[1])
clear()
random.seed(5)
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
GREY = (C(100, 100, 100), C(156, 156, 156))
hide = matter('ecaille_troll', C(74, 92, 68), C(126, 142, 104), 9, fine=60, grain=0.45, ao=1.8, belly=(0.80, 1.15, 1.10))
rough = matter('cuir_troll', C(74, 92, 68), C(132, 146, 106), 10, fine=60, grain=0.45, ao=1.8)
callus = matter('corne_troll', C(74, 74, 60), C(118, 112, 88), 12, grain=0.5, ao=1.6)
moss = matter('mousse', C(48, 74, 26), C(104, 128, 46), 34, grain=0.6, ao=1.4)
cap = matter('champignon', C(150, 62, 34), C(206, 108, 58), 26, ao=1.0)
pelt = matter('fourrure', C(56, 40, 28), C(118, 86, 58), 26, (2, 2, 0.5), grain=0.55, ao=1.6)
rope = matter('corde', C(120, 96, 58), C(176, 148, 98), 50, grain=0.5)
bone = matter('os', C(156, 140, 104), C(224, 212, 178), 16, grain=0.4, ao=1.5)
gum = matter('gueule', C(58, 22, 22), C(96, 40, 36), 20)
stone = matter('pierre', C(74, 72, 70), C(128, 124, 116), 9, grain=0.55, ao=1.6)
gold_eye = matter('lueur_or', C(250, 180, 40), C(255, 214, 90), 30, ao=0.1)
cyan = matter('lueur_cyan', C(90, 210, 240), C(180, 245, 255), 24, ao=0.1)
curse = matter('lueur_violette', C(150, 60, 220), C(206, 128, 255), 24, ao=0.1)
ember = matter('lueur_braise', C(240, 120, 30), C(255, 170, 70), 30, ao=0.1)
scarlet = matter('lueur_rouge', C(220, 40, 24), C(255, 90, 60), 30, ao=0.1)
dark = matter('noir', C(18, 14, 18), C(40, 34, 38), 20)
robe = matter('etoffe_nuit', C(42, 26, 78), C(82, 56, 128), 8, (1, 1, 0.35), weave=0.13, grain=0.35, ao=1.8)
lining = matter('etoffe_sombre', C(26, 18, 48), C(52, 36, 84), 9, weave=0.13, grain=0.35, ao=1.6)
gold = matter('metal_or', C(150, 104, 40), C(222, 176, 86), 26, grain=0.35, ao=1.5)
old_skin = matter('chair', C(166, 128, 104), C(208, 172, 146), 16, grain=0.35, ao=1.4)
beard = matter('barbe', C(150, 150, 156), C(224, 224, 222), 40, (4, 4, 0.3), grain=0.4, ao=1.3)
iron = matter('metal_noir', C(44, 44, 54), C(84, 84, 98), 12, grain=0.45, ao=1.7)
edge = matter('metal_gris', C(82, 82, 96), C(128, 128, 144), 14, grain=0.4, ao=1.5)
rag = matter('etoffe_pourpre', C(46, 14, 54), C(88, 34, 98), 9, (1, 1, 0.3), weave=0.13, grain=0.4, ao=1.6)
leather = matter('cuir', C(52, 34, 24), C(94, 64, 42), 14, grain=0.4, ao=1.5)
coat = matter('robe_grotte', *GREY, 24, fine=60, grain=0.55, ao=1.5)
leg_coat = matter('robe_patte', C(112, 112, 112), C(170, 170, 170), 24, fine=60, grain=0.5, ao=1.2)
second = matter('tapis_peau', *GREY, 14, grain=0.4, ao=1.2)
monsters = []


def part(name, pieces, angle=60):
    ob = join(pieces, name)
    soft(ob, angle)
    monsters.append(ob)


def eyes(x, y, z, r, material, slant=0.0):
    return [paint(ball((s * x, y, z), (r * 1.25, r, r * 0.8), (0, 0, s * slant), detail=2), material) for s in (-1, 1)]


# --- Troll : voûté, bras longs, le dos couvert de mousse et de champignons ---
trunk = [ball((0, 0.98, 0.0), (0.42, 0.34, 0.34)), ball((0, 0.90, -0.12), (0.34, 0.27, 0.28)), ball((0, 1.24, 0.07), (0.46, 0.32, 0.31)), ball((0, 1.44, 0.10), (0.34, 0.20, 0.26)), ball((0, 0.76, 0.0), (0.33, 0.18, 0.28))]
trunk += [ball((s * 0.40, 1.39, 0.03), (0.20, 0.17, 0.21)) for s in (-1, 1)] + [ball((s * 0.20, 1.20, -0.21), (0.20, 0.13, 0.11)) for s in (-1, 1)]
skull = [ball((0, 1.62, -0.15), (0.20, 0.20, 0.21)), ball((0, 1.50, -0.25), (0.19, 0.11, 0.16)), ball((0, 1.69, -0.31), (0.17, 0.045, 0.06)), ball((0, 1.50, -0.05), (0.21, 0.16, 0.18)),
         ball((0, 1.61, -0.39), (0.062, 0.075, 0.075)), ball((0, 1.565, -0.42), (0.082, 0.058, 0.065))] + [ball((s * 0.12, 1.575, -0.30), (0.065, 0.055, 0.06)) for s in (-1, 1)]
troll = [paint(fuse(trunk + skull, 2000, 0.017, 2), hide)]
troll += eyes(0.082, 1.640, -0.335, 0.026, gold_eye, 0.25)
troll.append(paint(ball((0, 1.475, -0.385), (0.125, 0.014, 0.045), detail=3), gum))
for s in (-1, 1):
    troll.append(paint(fuse(chain([[s * 0.095, 1.45, -0.375, 0.026, 0.03, 0.026], [s * 0.125, 1.53, -0.410, 0.020, 0.026, 0.020], [s * 0.120, 1.625, -0.400, 0.006, 0.010, 0.006]], 6), 90, 0.008, 1), bone))
    ear_ = chain([[s * 0.17, 1.63, -0.10, 0.05, 0.055, 0.028], [s * 0.29, 1.64, -0.05, 0.05, 0.060, 0.020], [s * 0.41, 1.56, -0.01, 0.018, 0.024, 0.010]], 6)
    troll.append(paint(fuse(ear_, 130, 0.010, 1), rough))
troll.append(paint(join([spike((x, 1.462, -0.40), (x, 1.492, -0.41), 0.010, 4) for x in (-0.055, -0.02, 0.02, 0.055)], 'dents'), bone))
lumps = [ball((0.32 * math.cos(a) * f, 1.44 - 0.20 * f + 0.04 * math.sin(a * 3), 0.25 + 0.08 * math.sin(a)), (0.13, 0.085, 0.09)) for a, f in ((0.2, 1), (1.1, 0.6), (2.0, 0.7), (2.9, 1), (4.2, 0.4), (5.2, 0.6))]
troll.append(paint(fuse(lumps, 340, 0.018, 1), moss))
troll.append(paint(fuse([ball((-0.40, 1.54, 0.05), (0.15, 0.055, 0.15)), ball((-0.30, 1.56, 0.12), (0.13, 0.06, 0.12))], 150, 0.016, 1), moss))
for x, y, z, r in ((0.16, 1.56, 0.25, 0.060), (0.24, 1.52, 0.27, 0.042), (-0.10, 1.50, 0.33, 0.050), (-0.42, 1.62, 0.06, 0.045)):
    troll += [paint(loft([[y - 0.05, r * 0.30, r * 0.30, x, z], [y + r * 0.7, r * 0.26, r * 0.26, x, z]], 8), bone), paint(ball((x, y + r * 0.8, z), (r, r * 0.55, r), detail=2), cap)]
kilt = [spike((0.37 * math.cos(a), 0.86, 0.32 * math.sin(a)), (0.42 * math.cos(a), 0.50 - 0.05 * (k % 3), 0.38 * math.sin(a)), 0.085, 5) for k in range(20) for a in [math.tau * k / 20]]
troll.append(paint(fuse([loft([[0.62, 0.40, 0.35, 0, 0], [0.76, 0.385, 0.335, 0, 0], [0.88, 0.40, 0.345, 0, 0]], 20, 0.08, 10)], 300, 0.02, 1), pelt))
troll.append(paint(join(kilt, 'pagne'), pelt))
troll.append(paint(loft([[0.835, 0.425, 0.365, 0, 0], [0.865, 0.435, 0.375, 0, 0], [0.895, 0.425, 0.365, 0, 0]], 24), rope))
troll.append(paint(fuse([ball((0.0, 0.84, -0.39), (0.075, 0.075, 0.05)), ball((0.0, 0.78, -0.39), (0.05, 0.05, 0.045))], 120, 0.010, 1), bone))
troll += [paint(ball((s * 0.028, 0.845, -0.435), (0.018, 0.020, 0.010), detail=1), dark) for s in (-1, 1)]
part('troll_corps', troll)
arm = chain([[0, 0.02, 0.0, 0.17, 0.16, 0.17], [0, -0.20, 0.0, 0.135, 0.16, 0.14], [0, -0.36, 0.0, 0.105, 0.12, 0.11], [0, -0.54, -0.01, 0.140, 0.15, 0.14], [0, -0.68, -0.02, 0.105, 0.10, 0.11]], 5)
arm += [ball((0, -0.77, -0.03), (0.115, 0.095, 0.120))] + [ball((x, -0.82, -0.10 + 0.02 * abs(x) * 10), (0.038, 0.065, 0.055), (0.5, 0, 0)) for x in (-0.075, 0.0, 0.075)]
part('troll_bras', [paint(fuse(arm, 620, 0.015, 2), rough), paint(fuse([ball((0, -0.36, 0.10), (0.075, 0.085, 0.05)), ball((0, 0.10, 0.02), (0.14, 0.06, 0.13))], 150, 0.015, 1), callus),
                    paint(loft([[-0.655, 0.128, 0.132, 0, -0.018], [-0.62, 0.142, 0.146, 0, -0.016], [-0.585, 0.140, 0.146, 0, -0.012]], 16), rope)] +
     [paint(spike((x, -0.875, -0.13), (x, -0.915, -0.175), 0.020, 5), bone) for x in (-0.075, 0.0, 0.075)])
leg = chain([[0, 0.02, 0.0, 0.18, 0.16, 0.19], [0, -0.20, -0.02, 0.150, 0.14, 0.16], [0, -0.34, -0.03, 0.130, 0.11, 0.14], [0, -0.50, 0.01, 0.120, 0.11, 0.13], [0, -0.60, 0.0, 0.130, 0.08, 0.15]], 5) + [ball((0, -0.645, -0.09), (0.150, 0.065, 0.20))]
part('troll_jambe', [paint(fuse(leg, 460, 0.015, 2), rough), paint(ball((0, -0.32, -0.14), (0.085, 0.085, 0.05)), callus)] + [paint(spike((x, -0.655, -0.25), (x * 1.1, -0.695, -0.34), 0.034, 5), bone) for x in (-0.09, 0.0, 0.09)])

# --- Sorcier : longue robe à étoiles, grand chapeau plissé, orbes ---
def folds(rings, seg, deep, count, material):
    verts, faces = [], []
    for k, (y, r, rz, x, z) in enumerate(rings):
        f = 1.0 - k / (len(rings) - 1)
        for j in range(seg):
            a = math.tau * j / seg
            w = 1.0 + deep * f * math.sin(a * count)
            verts.append((x + math.cos(a) * r * w, y, z + math.sin(a) * rz * w))
    faces = [(k * seg + j, k * seg + (j + 1) % seg, (k + 1) * seg + (j + 1) % seg, (k + 1) * seg + j) for k in range(len(rings) - 1) for j in range(seg)]
    faces += [tuple(range(seg)), tuple((len(rings) - 1) * seg + j for j in range(seg))]
    return paint(mesh('plis', verts, faces), material)


mage = [folds([[0.05, 0.47, 0.45, 0, 0.04], [0.20, 0.43, 0.40, 0, 0.03], [0.50, 0.34, 0.31, 0, 0.01], [0.80, 0.265, 0.225, 0, 0], [0.98, 0.225, 0.175, 0, 0], [1.20, 0.265, 0.180, 0, 0], [1.38, 0.300, 0.185, 0, 0], [1.48, 0.20, 0.135, 0, 0], [1.54, 0.09, 0.085, 0, 0]], 40, 0.075, 10, robe),
        folds([[0.045, 0.485, 0.465, 0, 0.04], [0.10, 0.472, 0.450, 0, 0.038]], 40, 0.075, 10, gold),
        paint(loft([[0.93, 0.238, 0.190, 0, 0], [0.98, 0.246, 0.196, 0, 0], [1.03, 0.240, 0.190, 0, 0]], 22), gold), paint(ball((0, 0.98, -0.20), (0.045, 0.045, 0.02), detail=2), cyan)]
mage += [paint(box((s * 0.045, 0.70, -0.262 - 0.02 * s), (0.032, 0.235, 0.010), 0.006, (0.16, 0, 0)), gold) for s in (-1, 1)]
mage.append(folds([[1.24, 0.375, 0.250, 0, 0.0], [1.36, 0.350, 0.235, 0, 0.0], [1.47, 0.235, 0.170, 0, 0.0], [1.56, 0.135, 0.125, 0, 0.01]], 36, 0.09, 9, lining))
mage += [paint(ball((0.355 * math.cos(a), 1.255, 0.238 * math.sin(a)), (0.016, 0.022, 0.016), detail=1), gold) for a in [math.tau * k / 18 for k in range(18)]]
mage.append(paint(fuse([ball((0, 1.645, -0.01), (0.118, 0.145, 0.130)), ball((0, 1.565, -0.06), (0.080, 0.080, 0.085)), ball((0, 1.692, -0.115), (0.092, 0.022, 0.035)), ball((0, 1.625, -0.150), (0.024, 0.050, 0.038)), ball((0, 1.592, -0.170), (0.028, 0.026, 0.030))] + [ball((s * 0.060, 1.600, -0.100), (0.040, 0.035, 0.035)) for s in (-1, 1)], 380, 0.008, 2), old_skin))
mage += eyes(0.046, 1.662, -0.128, 0.017, cyan, 0.2)
strands = [spike((0.075 * math.cos(a) * 1.1, 1.575 + 0.02 * math.sin(a * 2), -0.115 - 0.035 * math.sin(a)), (0.055 * math.cos(a), 1.12 + 0.10 * abs(math.cos(a)) + 0.03 * (k % 2), -0.235 - 0.02 * math.sin(a)), 0.034, 5) for k in range(13) for a in [math.pi * k / 12]]
strands += [spike((s * 0.012, 1.590, -0.178), (s * 0.115, 1.500, -0.165), 0.017, 5) for s in (-1, 1)] + [spike((s * 0.075, 1.695, -0.138), (s * 0.135, 1.728, -0.115), 0.016, 4) for s in (-1, 1)] + [spike((0, 1.55, -0.15), (0.0, 1.05, -0.25), 0.045, 6)]
strands += [spike((s * 0.110, 1.68, 0.02 + 0.03 * k), (s * 0.150, 1.40, 0.03 + 0.05 * k), 0.036, 5) for s in (-1, 1) for k in range(3)]
mage.append(paint(join(strands, 'barbe'), beard))
rim = folds([[1.735, 0.385, 0.375, 0, 0.0], [1.752, 0.395, 0.385, 0, 0.0], [1.775, 0.16, 0.16, 0, 0.0]], 36, 0.05, 5, lining)
hat = chain([[0, 1.77, 0.0, 0.158, 0.07, 0.158], [0.0, 1.90, 0.015, 0.135, 0.07, 0.130], [0.015, 2.04, 0.05, 0.098, 0.07, 0.095], [0.02, 2.17, 0.12, 0.062, 0.06, 0.062], [0.01, 2.25, 0.22, 0.034, 0.036, 0.040], [-0.01, 2.24, 0.31, 0.014, 0.016, 0.02]], 5)
mage += [rim, paint(fuse(hat, 380, 0.014, 1), lining), paint(loft([[1.785, 0.168, 0.168, 0, 0], [1.81, 0.170, 0.170, 0, 0.002], [1.835, 0.162, 0.162, 0, 0.004]], 20), gold), paint(ball((-0.01, 2.235, 0.325), (0.028, 0.028, 0.028), detail=2), cyan), paint(ball((0, 1.815, -0.168), (0.026, 0.030, 0.012), detail=2), cyan)]
part('sorcier_corps', mage)
part('sorcier_bras', [folds([[-0.60, 0.150, 0.165, 0, 0.02], [-0.44, 0.115, 0.125, 0, 0.012], [-0.22, 0.090, 0.095, 0, 0], [0.0, 0.098, 0.098, 0, 0], [0.07, 0.05, 0.05, 0, 0]], 22, 0.06, 6, robe), folds([[-0.612, 0.158, 0.173, 0, 0.02], [-0.575, 0.150, 0.165, 0, 0.02]], 22, 0.06, 6, gold),
                      paint(fuse([ball((0, -0.645, -0.005), (0.036, 0.055, 0.045))] + [ball((0.055 * math.sin(a), -0.715, -0.04 - 0.055 * math.cos(a)), (0.013, 0.045, 0.013)) for a in (-1.5, -0.75, 0.0, 0.75, 1.5)], 240, 0.007, 1), old_skin),
                      paint(ball((0, -0.80, -0.04), (0.066, 0.066, 0.066), detail=3), cyan)])
part('sorcier_jambe', [paint(fuse([ball((0, -0.62, -0.05), (0.075, 0.075, 0.13)), ball((0, -0.61, -0.18), (0.040, 0.035, 0.07)), ball((0, -0.57, -0.245), (0.022, 0.028, 0.025))], 160, 0.011, 1), leather), paint(loft([[-0.62, 0.07, 0.07, 0, 0.0], [-0.30, 0.075, 0.075, 0, 0.0], [0.0, 0.08, 0.08, 0, 0.0]], 10), lining)])

# --- Chevalier maudit : armure noire hérissée, fêlures violettes, cape en lambeaux ---
def plates(rings, material, seg=20):
    return paint(loft(rings, seg), material)


knight = [plates([[0.86, 0.225, 0.165, 0, 0], [0.98, 0.205, 0.155, 0, 0], [1.16, 0.262, 0.190, 0, -0.012], [1.32, 0.305, 0.200, 0, -0.010], [1.44, 0.285, 0.170, 0, 0], [1.53, 0.150, 0.115, 0, 0]], iron),
          plates([[1.50, 0.170, 0.150, 0, 0], [1.56, 0.185, 0.165, 0, 0], [1.60, 0.150, 0.140, 0, 0]], edge), paint(loft([[0.865, 0.250, 0.190, 0, 0], [0.90, 0.256, 0.196, 0, 0], [0.935, 0.248, 0.188, 0, 0]], 22), leather)]
for k in range(3): # tassettes
    knight.append(plates([[0.62 + 0.085 * k, 0.300 - 0.018 * k, 0.225 - 0.012 * k, 0, 0], [0.74 + 0.085 * k, 0.262 - 0.018 * k, 0.196 - 0.012 * k, 0, 0]], iron if k % 2 else edge))
knight += [paint(fuse([ball((0, 1.24, -0.175), (0.028, 0.150, 0.035)), ball((0, 1.24, -0.150), (0.17, 0.115, 0.045))], 260, 0.012, 1), edge), paint(box((0, 1.24, -0.212), (0.011, 0.125, 0.007), 0.003), curse), paint(box((0, 1.295, -0.203), (0.085, 0.011, 0.007), 0.003), curse)]
crack = lambda pts: [paint(join([spike(a, b, 0.009, 4) for a, b in zip(pts, pts[1:])] + [spike(b, a, 0.009, 4) for a, b in zip(pts, pts[1:])], 'felure'), curse)]
knight += crack([(0.14, 1.36, -0.178), (0.18, 1.29, -0.170), (0.16, 1.22, -0.172), (0.21, 1.13, -0.130)]) + crack([(-0.12, 1.14, -0.180), (-0.17, 1.08, -0.140), (-0.14, 1.02, -0.135)])
helm = plates([[1.555, 0.135, 0.150, 0, -0.005], [1.64, 0.158, 0.175, 0, -0.008], [1.76, 0.160, 0.172, 0, 0], [1.86, 0.128, 0.140, 0, 0.006], [1.93, 0.060, 0.070, 0, 0.01], [1.95, 0.01, 0.01, 0, 0.01]], iron)
knight += [helm, paint(fuse([ball((0, 1.70, -0.170), (0.020, 0.145, 0.022)), ball((0, 1.60, -0.165), (0.090, 0.055, 0.035))], 150, 0.009, 1), edge)]
knight += [paint(box((s * 0.068, 1.735, -0.166), (0.046, 0.012, 0.012), 0.004, (0, s * 0.35, s * -0.18)), curse) for s in (-1, 1)] + [paint(box((s * (0.035 + 0.026 * k), 1.615, -0.190 + 0.012 * k), (0.005, 0.024, 0.008), 0.001), dark) for s in (-1, 1) for k in range(3)]
for s in (-1, 1): # cornes et épaulières à pointes
    knight.append(paint(fuse(chain([[s * 0.135, 1.85, 0.0, 0.042, 0.042, 0.042], [s * 0.255, 1.92, 0.02, 0.034, 0.034, 0.034], [s * 0.335, 2.03, 0.01, 0.022, 0.024, 0.022], [s * 0.335, 2.17, -0.04, 0.005, 0.008, 0.005]], 7), 200, 0.009, 1), bone))
    knight.append(paint(loft([[-0.02, 0.055, 0.055, s * 0.138, 0.0], [0.02, 0.052, 0.052, s * 0.150, 0.0]], 10), edge))
    knight[-1].data.transform(Matrix.Translation(vec((0, 1.85, 0))))
    for k in range(3):
        knight.append(paint(fuse([ball((s * (0.36 + 0.035 * k), 1.515 - 0.055 * k, 0), (0.150 - 0.012 * k, 0.060, 0.175 - 0.010 * k), (0, 0, s * 0.35))], 130, 0.013, 1), iron if k % 2 else edge))
    knight += [paint(spike((s * (0.37 + 0.06 * k), 1.55 - 0.03 * k, z), (s * (0.44 + 0.10 * k), 1.70 - 0.05 * k, z * 1.3), 0.026, 6), edge) for k, z in ((0, -0.07), (1, 0.0), (0, 0.08))]
verts, faces, seg, rows = [], [], 22, 8
for r in range(rows):
    f = r / (rows - 1)
    for k in range(seg + 1):
        a = -1 + 2 * k / seg
        tear = (0.05 + 0.16 * random.random()) * (k % 2) if r == rows - 1 else 0.0
        verts.append((a * (0.27 + 0.17 * f), 1.48 - 1.27 * f + tear, 0.155 + 0.17 * f + 0.028 * f * math.sin(a * 14) - 0.05 * a * a))
faces = [(r * (seg + 1) + k, r * (seg + 1) + k + 1, (r + 1) * (seg + 1) + k + 1, (r + 1) * (seg + 1) + k) for r in range(rows - 1) for k in range(seg)]
cloak = mesh('cape', verts, faces)
apply(cloak, 'SOLIDIFY', thickness=0.014, offset=0.0)
knight.append(paint(cloak, rag))
part('chevalier_corps', knight, 40)
part('chevalier_bras', [plates([[-0.36, 0.072, 0.075, 0, 0], [-0.20, 0.088, 0.092, 0, 0], [0.0, 0.086, 0.090, 0, 0], [0.06, 0.05, 0.05, 0, 0]], iron, 14), plates([[-0.65, 0.066, 0.070, 0, 0], [-0.56, 0.078, 0.082, 0, 0], [-0.42, 0.096, 0.102, 0, 0], [-0.38, 0.075, 0.08, 0, 0]], edge, 14),
                        paint(fuse([ball((0, -0.36, 0.02), (0.090, 0.070, 0.095))], 110, 0.012, 1), iron), paint(spike((0, -0.36, 0.09), (0, -0.33, 0.22), 0.030, 6), edge), plates([[-0.68, 0.082, 0.088, 0, 0], [-0.60, 0.108, 0.114, 0, 0], [-0.59, 0.09, 0.095, 0, 0]], iron, 14),
                        paint(fuse([ball((0, -0.72, -0.005), (0.062, 0.062, 0.070))] + [ball((x, -0.755, -0.045), (0.018, 0.040, 0.030)) for x in (-0.045, -0.015, 0.015, 0.045)], 200, 0.008, 1), edge)], 40)
part('chevalier_jambe', [plates([[-0.42, 0.080, 0.088, 0, -0.01], [-0.22, 0.105, 0.112, 0, 0], [0.0, 0.112, 0.118, 0, 0], [0.05, 0.10, 0.10, 0, 0]], iron, 14), plates([[-0.78, 0.068, 0.076, 0, 0.008], [-0.62, 0.092, 0.104, 0, 0.012], [-0.48, 0.094, 0.102, 0, 0.0], [-0.42, 0.080, 0.088, 0, 0]], edge, 14),
                         paint(fuse([ball((0, -0.42, -0.07), (0.078, 0.082, 0.060))], 110, 0.012, 1), iron), paint(spike((0, -0.40, -0.11), (0, -0.33, -0.22), 0.026, 6), edge),
                         paint(fuse([ball((0, -0.795, -0.02), (0.080, 0.055, 0.115)), ball((0, -0.812, -0.13), (0.062, 0.038, 0.085)), spike((0, -0.815, -0.17), (0, -0.80, -0.28), 0.040, 6)], 200, 0.011, 1), iron), paint(box((0, -0.44, -0.095), (0.05, 0.006, 0.055), 0.002), curse)], 40)

# --- Chauve-souris géante ---
fuzz = lambda n, at, r, long, x: [spike((r[0] * u * 0.8 + at[0], r[1] * v * 0.8 + at[1], r[2] * w_ * 0.8 + at[2]), (r[0] * u * 1.0 + at[0], r[1] * v * 1.0 + at[1] - long * 0.3, r[2] * w_ + at[2] + long), x, 3)
                                 for _ in range(n) for q in [Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()] for u, v, w_ in [tuple(q)]]
bat = [paint(fuse([ball((0, 0.0, 0.05), (0.145, 0.140, 0.21)), ball((0, 0.04, -0.08), (0.150, 0.140, 0.14)), ball((0, 0.08, -0.24), (0.115, 0.110, 0.115)), ball((0, 0.055, -0.335), (0.060, 0.050, 0.055)), ball((0, -0.03, 0.24), (0.07, 0.07, 0.09))], 420, 0.012, 1), coat),
       paint(join(fuzz(70, (0, 0.02, 0.0), (0.155, 0.150, 0.23), 0.075, 0.022), 'poils'), coat)]
bat += [paint(ball((s * 0.052, 0.112, -0.330), (0.021, 0.021, 0.016), detail=2), ember) for s in (-1, 1)] + [paint(ball((0, 0.080, -0.388), (0.032, 0.026, 0.014), detail=2), second)] + [paint(spike((s * 0.026, 0.030, -0.365), (s * 0.024, -0.035, -0.372), 0.011, 5), bone) for s in (-1, 1)]
for s in (-1, 1):
    o = loft([[0, 0.030, 0.018, 0, 0], [0.09, 0.062, 0.020, 0, 0], [0.17, 0.045, 0.014, 0, 0], [0.25, 0.005, 0.005, 0, 0]], 10)
    i = ball((0, 0.105, -0.012), (0.040, 0.085, 0.012), detail=2)
    for ob in (o, i):
        ob.data.transform(Matrix.Translation(vec((s * 0.066, 0.14, -0.225))) @ Euler((0.15, s * 0.42, 0)).to_matrix().to_4x4())
    bat += [paint(o, coat), paint(i, second)]
    bat.append(paint(fuse(chain([[s * 0.05, -0.10, 0.20, 0.022, 0.022, 0.022], [s * 0.07, -0.17, 0.28, 0.014, 0.014, 0.014]], 4), 50, 0.008, 1), coat))
part('chauve_souris_corps', bat)
for s, side in ((1, 'd'), (-1, 'g')):
    wrist = (s * 0.42, 0.10, -0.24)
    tips = [(s * 0.98, 0.02, -0.02), (s * 0.80, 0.0, 0.22), (s * 0.52, 0.0, 0.34), (0.0, 0.0, 0.26)]
    verts, faces = [], []
    # Voile : entre deux doigts, le bord se creuse et la peau se bombe.
    for a, b in zip(tips, tips[1:]):
        base = len(verts)
        n, m = 7, 5
        for i in range(m + 1):
            for k in range(n + 1):
                f, g = k / n, i / m
                p = mix(mix(wrist, a, g), mix(wrist, b, g), f)
                dip = math.sin(f * math.pi) * g
                p = mix(p, wrist, 0.20 * dip * g)
                p[1] += 0.045 * dip
                verts.append(tuple(p))
        faces += [(base + i * (n + 1) + k, base + i * (n + 1) + k + 1, base + (i + 1) * (n + 1) + k + 1, base + (i + 1) * (n + 1) + k) for i in range(m) for k in range(n)]
    base = len(verts)
    verts += [(0, 0, -0.14), wrist, (0, 0, 0.26)]
    faces.append((base, base + 1, base + 2))
    web = mesh('voile', verts, faces)
    apply(web, 'SOLIDIFY', thickness=0.007, offset=0.0)
    bones = [(((0, 0, -0.10), wrist), 0.026, 0.020)] + [((wrist, t), 0.017, 0.006) for t in tips[:3]]
    out = [paint(web, second)] + [paint(fuse(chain([[*a, r0, r0, r0], [*b, r1, r1, r1]], 26, 1), 90, 0.007, 0), coat) for (a, b), r0, r1 in bones] + [paint(spike(wrist, (s * 0.44, 0.15, -0.34), 0.016, 5), bone)]
    part('chauve_souris_aile_' + side, out)

# --- Araignée des grottes ---
abdomen = fuse([ball((0, 0.56, 0.52), (0.36, 0.32, 0.43)), ball((0, 0.60, 0.40), (0.30, 0.28, 0.30)), ball((0, 0.50, 0.92), (0.08, 0.08, 0.10))], 560, 0.024, 2)
spider = [paint(fuse([ball((0, 0.44, -0.10), (0.225, 0.155, 0.27)), ball((0, 0.47, -0.30), (0.150, 0.125, 0.13)), ball((0, 0.46, 0.14), (0.10, 0.09, 0.12))], 420, 0.016, 2), coat), paint(abdomen, coat)]
spider.append(paint(join(fuzz(110, (0, 0.56, 0.52), (0.375, 0.335, 0.45), 0.085, 0.017) + fuzz(36, (0, 0.45, -0.10), (0.235, 0.165, 0.28), 0.055, 0.013), 'poils'), coat))
for k in range(4): # chevrons du dos
    z = 0.30 + 0.15 * k
    top = 0.56 + 0.335 * math.sqrt(max(0.0, 1 - ((z - 0.50) / 0.45) ** 2))
    for s in (-1, 1):
        spider.append(paint(ball((s * (0.065 - 0.008 * k), top - 0.022, z), (0.085 - 0.014 * k, 0.022, 0.030), (0, s * 0.55, s * -0.25), detail=2), second))
for s in (-1, 1):
    spider += [paint(ball((s * x, y, z), (r, r, r), detail=2), scarlet) for x, y, z, r in ((0.045, 0.535, -0.408, 0.034), (0.108, 0.525, -0.370, 0.026), (0.050, 0.590, -0.350, 0.020), (0.105, 0.578, -0.310, 0.016))]
    spider.append(paint(fuse(chain([[s * 0.065, 0.42, -0.385, 0.050, 0.055, 0.045], [s * 0.070, 0.32, -0.435, 0.040, 0.050, 0.038]], 5), 110, 0.010, 1), leg_coat))
    spider.append(paint(fuse(chain([[s * 0.068, 0.29, -0.445, 0.022, 0.026, 0.022], [s * 0.040, 0.20, -0.450, 0.006, 0.010, 0.006]], 6), 60, 0.007, 1), dark))
    spider.append(paint(fuse(chain([[s * 0.13, 0.42, -0.34, 0.028, 0.028, 0.028], [s * 0.19, 0.44, -0.46, 0.024, 0.024, 0.024], [s * 0.16, 0.32, -0.55, 0.012, 0.014, 0.012]], 6), 110, 0.009, 1), leg_coat))
part('araignee_corps', spider)
for s, side in ((1, 'd'), (-1, 'g')):
    limbs = [([0, 0, 0], [s * 0.42, 0.34, 0], 0.050, 0.038, leg_coat), ([s * 0.42, 0.34, 0], [s * 0.74, -0.08, 0], 0.042, 0.026, leg_coat), ([s * 0.74, -0.08, 0], [s * 0.86, -0.42, 0], 0.026, 0.007, second)]
    out = []
    for a, b, r0, r1, m in limbs:
        out.append(paint(fuse(chain([[*a, r0 * 0.8, r0 * 0.8, r0 * 0.8], [*mix(a, b, 0.4), r0, r0, r0], [*b, r1, r1, r1]], 11), 100, 0.010, 1), m))
        d = Vector(b) - Vector(a)
        out.append(paint(join([spike(tuple(Vector(a) + d * f), tuple(Vector(a) + d * (f + 0.10) + Vector((0, 0.05 * math.sin(q), 0.07 * math.cos(q)))), 0.009, 3) for k in range(9) for f, q in [((k + 0.5) / 10, k * 2.4)]], 'crins_pattes'), m))
    part('araignee_patte_' + side, out)
part('rocher_lance', [paint(fuse([ball((0, 0, 0), (0.44, 0.36, 0.40)), box((0.10, 0.06, -0.08), (0.30, 0.26, 0.28), 0.06, (0.4, 0.5, 0.2)), box((-0.14, -0.05, 0.10), (0.27, 0.25, 0.27), 0.06, (-0.3, 0.7, -0.3))], 260, 0.03, 0), stone)], 30)

total = 0
for ob in monsters:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
unwrap(monsters)
bake(monsters, 1024, OUT + '/monstres.png', 12)
export(monsters, OUT + '/monstres.glb')
