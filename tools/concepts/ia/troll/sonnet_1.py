"""Troll 1 de sonnet, « Le Vieux des Sapins » : un troll des bois, peau d'écorce, long nez,
grandes oreilles, barbe de racines et de lichen, une petite sapinière sur la bosse, mousse qui
pend, champignons qui luisent, baudrier à l'ambre, crâne à la ceinture et un jeune sapin
déraciné qui serre un rocher en guise de massue.

python sonnet_1.py <copie du jeu> <dossier de sortie> [--brouillon]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sonnet_commun as sc
from sonnet_commun import V, UP, SIDES, forme, kit, painter, np, mirror

forme.clear()
rnd = random.Random(11)
batch, tiny = sc.Batch(), sc.Batch()  # batch : grandes pièces dépliées ; tiny : palette

EYE_Y, EYE_Z, EYE_X = 1.628, -0.306, 0.080


def eye_at(s):
    return V((s * EYE_X, EYE_Y, EYE_Z))


# =============================================================================
# Torse et tête (une seule peau)
# =============================================================================
torso = sc.balls([
    ((0.0, 0.74, 0.02), (0.30, 0.15, 0.25)),
    ((0.0, 0.86, -0.06), (0.335, 0.20, 0.285)),
    ((0.0, 0.99, -0.085), (0.375, 0.245, 0.315)),
    ((0.0, 1.15, -0.02), (0.385, 0.235, 0.295)),
    ((0.0, 1.27, -0.02), (0.385, 0.19, 0.27)),
    ((0.0, 1.39, 0.12), (0.425, 0.235, 0.295)),   # la bosse
    ((0.0, 1.22, 0.14), (0.355, 0.30, 0.24)),
    ((0.0, 1.50, -0.06), (0.20, 0.17, 0.19)),     # nuque épaisse
])
for s in SIDES:
    torso += sc.balls([
        ((s * 0.165, 1.27, -0.19), (0.165, 0.11, 0.095), (0, 0, s * 0.18)),   # pectoraux
        ((s * 0.40, 1.395, 0.03), (0.185, 0.175, 0.195)),                     # épaules
        ((s * 0.215, 1.515, 0.045), (0.175, 0.10, 0.165), (0, 0, -s * 0.35)),  # trapèzes
        ((s * 0.30, 1.12, 0.08), (0.14, 0.215, 0.155)),                       # grands dorsaux
        ((s * 0.155, 0.755, 0.125), (0.17, 0.13, 0.15)),                      # fesses
        ((s * 0.17, 1.31, 0.23), (0.13, 0.11, 0.075), (0, 0, s * 0.5)),        # omoplates
    ])

head = sc.balls([
    ((0.0, 1.665, -0.135), (0.182, 0.170, 0.185)),
    ((0.0, 1.595, -0.055), (0.170, 0.150, 0.160)),
    ((0.0, 1.705, -0.235), (0.135, 0.070, 0.095)),
    ((0.0, 1.515, -0.285), (0.115, 0.060, 0.085)),   # museau
    ((0.0, 1.420, -0.245), (0.172, 0.088, 0.150)),   # mâchoire
    ((0.0, 1.388, -0.305), (0.100, 0.068, 0.074)),   # menton
])
for s in SIDES:
    head += sc.balls([
        ((s * 0.128, 1.580, -0.260), (0.072, 0.056, 0.072)),   # pommettes
        ((s * 0.125, 1.500, -0.260), (0.082, 0.078, 0.085)),   # bajoues
        ((s * 0.140, 1.465, -0.165), (0.078, 0.090, 0.090)),   # angle de la mâchoire
    ])
    # arcade : un bourrelet épais qui surplombe l'œil
    head.append(sc.curve_tube('derme', [mirror((0.012, 1.668, -0.335), s), mirror((0.062, 1.688, -0.352), s),
                                         mirror((0.118, 1.684, -0.330), s), mirror((0.165, 1.648, -0.268), s)],
                              [0.030, 0.034, 0.030, 0.018], 12, 1.0, 26))

# le grand nez tombant des trolls d'autrefois
nose = [sc.curve_tube('derme', [(0.0, 1.668, -0.325), (0.0, 1.615, -0.385), (0.0, 1.566, -0.437), (0.0, 1.540, -0.445)],
                      [0.022, 0.031, 0.040, 0.036], 14, 1.0, 26)]
nose += sc.balls([
    ((0.0, 1.548, -0.448), (0.055, 0.052, 0.052)),
    ((0.0, 1.592, -0.405), (0.030, 0.030, 0.030)),
])
for s in SIDES:
    nose += sc.balls([((s * 0.044, 1.543, -0.402), (0.040, 0.036, 0.042))])

# lèvres : la basse avance (sous la défense), la haute s'efface sous le nez
lip_up = [(-0.128, 1.492, -0.292), (-0.080, 1.484, -0.352), (0.0, 1.478, -0.370), (0.080, 1.484, -0.352), (0.128, 1.492, -0.292)]
lip_low = [(-0.128, 1.448, -0.290), (-0.078, 1.425, -0.362), (0.0, 1.418, -0.384), (0.078, 1.425, -0.362), (0.128, 1.448, -0.290)]
lips = [sc.curve_tube('derme', lip_up, [0.012, 0.017, 0.018, 0.017, 0.012], 10, 1.0, 30),
        sc.curve_tube('derme', lip_low, [0.015, 0.026, 0.028, 0.026, 0.015], 10, 1.0, 30)]

# creux : orbites, narines, bouche entrouverte
sockets = sc.cutter([forme.ball((s * EYE_X, EYE_Y + 0.002, -0.350), (0.047, 0.035, 0.047)) for s in SIDES])
nostrils = sc.cutter([forme.ball((s * 0.029, 1.514, -0.438), (0.017, 0.026, 0.024), (0.4, 0, s * 0.4)) for s in SIDES])
mouth_parts = []
for i in range(9):
    x = -0.112 + 0.028 * i
    z = -0.372 + 4.6 * x * x
    mouth_parts.append(forme.ball((x, 1.452 + 0.9 * x * x, z + 0.02), (0.030, 0.017, 0.070)))
mouth = sc.cutter(mouth_parts)

for s in SIDES:   # le bourrelet de lèvre d'où sort chaque défense
    lips += sc.balls([((s * 0.100, 1.428, -0.366), (0.037, 0.029, 0.035))])
body = sc.skin('derme_corps', torso + head + nose + lips, 0.0062, [sockets, nostrils, mouth], smooth=3)
lids = []
for s in SIDES:
    lids += sc.lid_tubes('derme', eye_at(s), s, 0.031, 0.62, 0.55, 0.0135, 0.010, 0.010)
body = sc.skin('derme_corps', [body] + lids, 0.0058, smooth=1)
forme.paint(body, kit.material('derme'))

# --- Sculpture ----------------------------------------------------------------
LINES = []
for s in SIDES:
    LINES.append(('pec', [mirror((0.02, 1.165, -0.36), s), mirror((0.15, 1.15, -0.34), s), mirror((0.26, 1.175, -0.28), s),
                          mirror((0.34, 1.24, -0.18), s)], 0.022, 0.014))
    LINES.append(('flanc', [mirror((0.30, 1.085, -0.20), s), mirror((0.40, 1.05, -0.06), s)], 0.015, 0.008))
    LINES.append(('flanc', [mirror((0.29, 1.020, -0.21), s), mirror((0.39, 0.985, -0.08), s)], 0.015, 0.008))
    LINES.append(('flanc', [mirror((0.28, 0.955, -0.22), s), mirror((0.37, 0.925, -0.10), s)], 0.015, 0.007))
    LINES.append(('omoplate', [mirror((0.06, 1.42, 0.40), s), mirror((0.11, 1.26, 0.40), s), mirror((0.24, 1.18, 0.34), s)], 0.026, 0.010))
    LINES.append(('cou', [mirror((0.07, 1.53, -0.19), s), mirror((0.15, 1.46, -0.14), s), mirror((0.22, 1.42, -0.12), s)], 0.020, 0.012))
    LINES.append(('pli_nez', [mirror((0.052, 1.548, -0.42), s), mirror((0.098, 1.515, -0.37), s), mirror((0.135, 1.463, -0.31), s)], 0.012, 0.009))
    LINES.append(('cerne', [mirror((0.035, 1.600, -0.345), s), mirror((0.078, 1.582, -0.352), s), mirror((0.128, 1.604, -0.32), s)], 0.008, 0.006))
    LINES.append(('patte', [mirror((0.122, 1.642, -0.318), s), mirror((0.152, 1.652, -0.290), s)], 0.006, 0.005))
    LINES.append(('patte', [mirror((0.123, 1.625, -0.320), s), mirror((0.156, 1.615, -0.292), s)], 0.006, 0.005))
    LINES.append(('joue', [mirror((0.145, 1.555, -0.30), s), mirror((0.165, 1.505, -0.26), s), mirror((0.158, 1.455, -0.22), s)], 0.009, 0.006))
LINES += [
    ('sternum', [(0.0, 1.355, -0.30), (0.0, 1.26, -0.345), (0.0, 1.17, -0.355)], 0.022, 0.012),
    ('ventre', [(-0.27, 1.035, -0.33), (-0.12, 1.00, -0.40), (0.0, 0.99, -0.415), (0.12, 1.00, -0.40), (0.27, 1.035, -0.33)], 0.024, 0.014),
    ('ventre', [(-0.24, 0.875, -0.32), (-0.10, 0.855, -0.385), (0.0, 0.85, -0.395), (0.10, 0.855, -0.385), (0.24, 0.875, -0.32)], 0.020, 0.012),
    ('echine', [(0.0, 1.50, 0.38), (0.0, 1.30, 0.45), (0.0, 1.10, 0.38), (0.0, 0.88, 0.28)], 0.030, 0.016),
    ('front', [(-0.11, 1.726, -0.30), (-0.04, 1.737, -0.335), (0.04, 1.732, -0.335), (0.11, 1.722, -0.30)], 0.008, 0.006),
    ('front', [(-0.095, 1.754, -0.28), (0.0, 1.766, -0.31), (0.095, 1.752, -0.28)], 0.007, 0.005),
    ('front', [(-0.06, 1.708, -0.33), (0.01, 1.702, -0.345), (0.07, 1.710, -0.325)], 0.006, 0.005),
    ('sillon_nez', [(0.0, 1.508, -0.49), (0.0, 1.565, -0.49)], 0.007, 0.004),
    ('menton', [(-0.05, 1.372, -0.365), (0.0, 1.362, -0.375), (0.05, 1.372, -0.365)], 0.008, 0.006),
]
surf = kit.Surface(body)
snapped = []
for tag, pts, width, depth in LINES:
    line = surf.line(pts, 22)
    kit.groove(body, line, width, depth, depth * 0.35)
    snapped.append((tag, line))

# verrues, nœuds et petites boules de chair
WARTS = [((0.032, 1.566, -0.498), 0.017), ((-0.040, 1.530, -0.480), 0.011), ((0.095, 1.565, -0.35), 0.013),
         ((-0.060, 1.368, -0.375), 0.015), ((0.040, 1.755, -0.29), 0.013), ((-0.128, 1.70, -0.26), 0.010),
         ((0.12, 1.33, -0.30), 0.016), ((0.14, 1.30, -0.32), 0.010), ((-0.33, 1.34, -0.18), 0.018),
         ((0.075, 1.80, -0.17), 0.016), ((-0.09, 1.78, -0.21), 0.012), ((0.02, 1.83, -0.13), 0.011),
         ((0.33, 1.05, -0.24), 0.015), ((0.36, 1.00, -0.20), 0.011), ((-0.20, 0.92, -0.37), 0.014)]
placed_warts = sc.warts(body, WARTS)
sc.warts(body, [((0.0, 0.925, -0.42), 0.050)], -0.8)   # nombril
kit.noise_skin(body, 15, 0.0034, 7)
kit.noise_skin(body, 46, 0.0012, 9)

FACE = lambda p: (p[:, 1] > 1.34) & (p[:, 2] < -0.09) & (np.abs(p[:, 0]) < 0.24)
sc.decimate_region(body, FACE, 6000)
sc.decimate_region(body, lambda p: ~FACE(p), 3400)
body_surf = kit.Surface(body)

# --- Les yeux, la bouche -------------------------------------------------------
for s in SIDES:
    sc.eyeball(tiny, eye_at(s) + V((0, -0.001, 0.003)), 0.0315, s, look=(-0.02, -0.04), iris_size=0.68)
kit.ball(tiny, 'langue', (0.0, 1.425, -0.300), (0.062, 0.014, 0.055), 14, 8)

# défenses du bas, épaisses et cassées d'un côté
sc.tusk(tiny, 'ivoire', [(0.092, 1.427, -0.352), (0.112, 1.462, -0.394), (0.116, 1.515, -0.388), (0.108, 1.548, -0.372)], 0.025, 0.004, 8, 12)
sc.tusk(tiny, 'ivoire', [(-0.092, 1.427, -0.352), (-0.112, 1.462, -0.396), (-0.113, 1.505, -0.392)], 0.026, 0.012, 8, 10)
lower_at = lambda x: V((x, 1.434 + 0.75 * x * x, -0.362 + 3.6 * x * x))
upper_at = lambda x: V((x, 1.466 + 0.75 * x * x, -0.358 + 3.6 * x * x))


def blunt_tooth(base, height, r, up=1, lean=0.0):
    tip = base + V((lean, up * height, -0.002))
    kit.tube(tiny, 'ivoire', [base - V((0, up * 0.006, 0)), base.lerp(tip, 0.6), tip], [r, r * 0.86, r * 0.34], 7, 0.8, 0.0, 0.85)


for x, h, r, lean in ((-0.058, 0.027, 0.0125, -0.004), (-0.020, 0.038, 0.0130, 0.003), (0.022, 0.018, 0.0115, 0.0), (0.056, 0.030, 0.0120, 0.004)):
    blunt_tooth(lower_at(x), h, r, 1, lean)
for x, h, r in ((-0.041, 0.017, 0.010), (0.004, 0.021, 0.011), (0.045, 0.012, 0.009)):
    blunt_tooth(upper_at(x), h, r, -1)

# oreilles : grandes, tombantes, entaillées, avec un anneau d'un côté
ears = []
for s in SIDES:
    notches = [(0.62, 0.55)] if s > 0 else [(0.40, 0.35), (0.72, 0.45)]
    e = sc.ear('derme', (s * 0.158, 1.640, -0.135), (s * 0.495, 1.672, -0.075), 0.104, (s * -0.12, 0.04, -1.0),
               0.16, 0.040, 0.016, notches, 'oreille%s' % ('D' if s > 0 else 'G'), 520)
    ears.append(e)
ear_surf = kit.Surface(ears[0])
kit.torus(tiny, 'metal_bronze', (0.418, 1.586, -0.082), (0.25, 0.1, -1.0), 0.032, 0.0068, 18, 8)

# =============================================================================
# Sourcils, crinière et barbe de lichen et de racines
# =============================================================================
brows = []
brow_marks = []
for s in SIDES:
    strands = []
    for k in range(9):
        t = k / 8
        base = V((s * (0.022 + 0.135 * t), 1.694 + 0.020 * math.sin(t * math.pi) - 0.026 * t * t, -0.358 + 0.080 * t * t))
        base = body_surf.near(base)[0]
        lift = rnd.uniform(0.008, 0.052) * (1.0 - 0.6 * t)
        end = base + V((s * rnd.uniform(0.020, 0.062), lift + 0.012 - 0.040 * t, rnd.uniform(-0.022, 0.012) + 0.028 * t))
        mid = base.lerp(end, 0.5) + V((0, 0.008, -0.010))
        strands.append(([base + V((-s * 0.004, 0, 0.012)), mid, end], [0.0080, 0.0072, 0.0012]))
    brows.append(sc.locks('sourcil_%s' % ('D' if s > 0 else 'G'), 'sourcil', strands, 0.0032, 270, 2, 0.30, 8))
    brow_marks += sc.strand_marks(brows[-1], strands, ['sourcil'], (38, 42, 24), (150, 152, 110), 4, 0.0018, 11)

# crinière : du sommet du crâne et des tempes, qui tombe sur la nuque
roots = []
for p, n in sc.scatter(body, lambda g, n: ((g[:, 1] > 1.58) & (g[:, 2] > -0.07) & (np.abs(g[:, 0]) < 0.19)).astype(np.float32), 20, 3, 0.036):
    roots.append((p, (n * 0.7 + V((0, 0.15, 0.7)))))
sc.strands(tiny, 'lichen', roots, 0.23, 0.0078, 0.90, 0.34, 4, 3, 4)
# quelques mèches rebelles au sommet
for i, (x, z) in enumerate(((-0.05, -0.16), (0.02, -0.12), (0.075, -0.19), (-0.10, -0.08), (0.04, -0.05), (-0.015, -0.02))):
    p = body_surf.top(x, z)
    kit.tuft(tiny, 'sourcil', p - V((0, 0.006, 0)), V((x * 2.0, 0.75, 0.55)), rnd.uniform(0.08, 0.14), 0.0075, 1.0, 3, 3, 0.7, 0.2, 1.0)


# barbe : une masse de mèches de lichen qui suit la mâchoire, traversée de racines torsadées
def chin_point(x, z):
    hit = body_surf.cast((x, 1.22, z - 0.02), (x, 1.52, z - 0.02))
    return hit[0] if hit else V((x, 1.35, z))


beard_strands = []
for i, (x, z, ln, r) in enumerate(((0.000, -0.345, 0.30, 0.034), (0.040, -0.335, 0.25, 0.030), (-0.042, -0.336, 0.26, 0.030),
                                   (0.078, -0.312, 0.20, 0.028), (-0.080, -0.312, 0.21, 0.028), (0.112, -0.272, 0.15, 0.024),
                                   (-0.114, -0.272, 0.15, 0.024), (0.022, -0.350, 0.19, 0.022), (-0.020, -0.348, 0.21, 0.022),
                                   (0.135, -0.215, 0.14, 0.022), (-0.137, -0.215, 0.14, 0.022), (0.060, -0.340, 0.17, 0.020),
                                   (-0.062, -0.345, 0.16, 0.018), (0.000, -0.375, 0.14, 0.018), (0.098, -0.318, 0.11, 0.017),
                                   (-0.100, -0.318, 0.12, 0.017))):
    start = chin_point(x, z) + V((0, 0.022, 0.012))
    wob = rnd.uniform(-0.022, 0.022)
    mid = start + V((x * 0.22 + wob, -ln * 0.42, -0.038 + abs(x) * 0.10))
    low = start + V((x * 0.38 - wob * 0.6, -ln * 0.74, -0.030 + abs(x) * 0.18))
    end = start + V((x * 0.50 + wob * 0.8, -ln * 1.02, -0.040 + abs(x) * 0.22))
    beard_strands.append(([start, mid, low, end], [r * 0.72, r * 0.82, r * 0.50, 0.0025]))
for s in SIDES:   # favoris
    for k in range(4):
        t = k / 3
        p, n = body_surf.near((s * (0.172 - 0.030 * t), 1.555 - 0.135 * t, -0.155 - 0.075 * t))
        end = p + V((s * 0.028, -0.085 - 0.04 * t, -0.022))
        beard_strands.append(([p - n * 0.006, p.lerp(end, 0.5) + n * 0.022, end], [0.018, 0.017, 0.003]))
beard = sc.locks('barbe_masse', 'barbe_lichen', beard_strands, 0.0048, 2100, 4, 0.34, 10)
beard_marks = sc.strand_marks(beard, beard_strands, ['barbe_lichen'], (50, 56, 34), (166, 168, 122), 7, 0.0030)
for x, z, ln, phase in ((0.030, -0.385, 0.36, 0.0), (-0.052, -0.375, 0.30, 2.0), (0.078, -0.345, 0.25, 4.0)):
    start = chin_point(x, z + 0.04) + V((0, -0.030, -0.030))
    path = kit.curve([start, start + V((x * 0.3, -ln * 0.4, -0.042)), start + V((x * 0.5, -ln * 0.75, -0.022)), start + V((x * 0.8, -ln, -0.052))], 9)
    pts = [q + V((math.cos(phase + k * 1.4), 0.0, math.sin(phase + k * 1.4))) * 0.010 * (1 - k / 9) for k, q in enumerate(path)]
    kit.tube(tiny, 'racine_barbe', pts, [0.017, 0.013, 0.009, 0.005, 0.002], 5, 1.0, 0.0, 1.0, 1.4, 0.10)
    kit.tube(tiny, 'racine_barbe', kit.curve([pts[4], pts[4] + V((0.028, -0.030, -0.014)), pts[4] + V((0.034, -0.078, -0.010))], 5), [0.007, 0.004, 0.001], 4, 1.0, 0.2, 1.0)

# =============================================================================
# La bosse : nappes de mousse, sapins, champignons, nid
# =============================================================================
BACK_STRAP = [(0.37, 1.46, 0.02), (0.24, 1.43, 0.29), (0.02, 1.28, 0.42), (-0.20, 1.07, 0.34), (-0.34, 0.90, 0.16), (-0.37, 0.86, -0.05)]
strap_samples = np.asarray([tuple(body_surf.near(q)[0]) for q in kit.curve(BACK_STRAP, 48)], np.float32)


def moss_weight(g, n):
    x, y, z = g[:, 0], g[:, 1], g[:, 2]
    back = sc.smoothstep(0.02, 0.16, z) * sc.smoothstep(0.98, 1.14, y)
    top = sc.smoothstep(0.40, 0.72, n[:, 1]) * sc.smoothstep(1.30, 1.45, y) * sc.smoothstep(-0.14, 0.02, z)
    w = np.clip(np.maximum(back, top), 0, 1)
    w *= sc.smoothstep(0.40, 0.54, painter.fbm(g, 6.5, 4, 21))
    w *= 1.0 - (sc.smoothstep(1.55, 1.66, y) * sc.smoothstep(0.10, -0.02, z))
    crown = sc.smoothstep(1.72, 1.80, y) * sc.smoothstep(-0.14, -0.02, z) * sc.smoothstep(0.40, 0.60, painter.fbm(g, 11, 3, 33))
    gap = np.sqrt(((g[:, None, :] - strap_samples[None, :, :]) ** 2).sum(axis=2)).min(axis=1)
    return np.maximum(w, crown) * sc.smoothstep(0.050, 0.085, gap)


moss = sc.shell(body, moss_weight, 0.036, 'mousse', 'mousse_dos', 19, 0.75, 6, 0.0085, 1, 1150)
moss_surf = kit.Surface(moss)
for p, n in sc.scatter(moss, lambda g, n: sc.smoothstep(-0.2, 0.5, n[:, 1]).astype(np.float32), 92, 5, 0.040):
    kit.spike(tiny, 'mousse', p - n * 0.006, p + n * rnd.uniform(0.016, 0.032) + V((rnd.uniform(-1, 1), rnd.uniform(-0.3, 1), rnd.uniform(-1, 1))) * 0.010,
              rnd.uniform(0.008, 0.014), 3, 0.1, 1.0)

# lichen barbu qui pend du bord des nappes (surtout derrière et sous les épaules)
fringe = sc.scatter(moss, lambda g, n: (sc.smoothstep(1.34, 1.16, g[:, 1]) + sc.smoothstep(0.2, -0.4, n[:, 1]) * 0.7).astype(np.float32), 9, 8, 0.12)
for i, (p, n) in enumerate(fringe):
    side = n.orthogonal().normalized()
    for k in range(3):
        off = side * (k - 1.0) * 0.018 + V((rnd.uniform(-0.008, 0.008), rnd.uniform(-0.01, 0.01), rnd.uniform(-0.008, 0.008)))
        sc.hanging(tiny, 'lichen', p + off - n * 0.006, rnd.uniform(0.09, 0.25), rnd.uniform(0.0075, 0.0110), n * 0.036, 0.011, i * 7 + k, 3, 4)


def fir(base, top, trunk_radius, tiers, reach, seed):
    r = random.Random(seed)
    base, top = V(base), V(top)
    axis = (top - base).normalized()
    u = axis.orthogonal().normalized()
    w = axis.cross(u)
    path = kit.curve([base - axis * 0.05, base.lerp(top, 0.5) + u * 0.012 * r.uniform(-1, 1), top], 7)
    kit.tube(batch, 'ecorce', path, [trunk_radius * 1.3, trunk_radius, trunk_radius * 0.7, trunk_radius * 0.4, trunk_radius * 0.14], 5, 1.0, 0.0, 1.0, 0.0, 0.12)
    for i in range(tiers):
        f = 0.14 + 0.80 * i / max(tiers - 1, 1)
        c = base.lerp(top, f)
        rr = reach * (1.10 - f * 0.92) + 0.014
        for layer, (count, scale, lift) in enumerate(((5, 1.0, 0.0), (2, 0.72, 0.042))):
            for k in range(count):
                a = math.tau * k / count + i * 0.62 + layer * 0.55 + r.uniform(-0.16, 0.16)
                d = u * math.cos(a) + w * math.sin(a)
                direction = (d - axis * (0.22 + 0.18 * r.random()) - UP * 0.08).normalized()
                length = rr * scale * r.uniform(0.85, 1.18)
                sc.frond(tiny, 'sapin', c + axis * lift * (tiers - i) / tiers + d * trunk_radius * (1 - f), direction, axis,
                         length, length * 0.92, 3, 0.30, 0.02 + 0.25 * f, 0.55 + 0.45 * f, 0.16)
    for k in range(5):
        a = math.tau * k / 5
        d = u * math.cos(a) + w * math.sin(a)
        sc.frond(tiny, 'sapin', top - axis * 0.028, (axis + d * 0.55).normalized(), d, 0.060, 0.038, 2, 0.0, 0.45, 1.0, 0.1)
    for k in range(2):   # pommes de pin
        a = r.uniform(0, math.tau)
        d = u * math.cos(a) + w * math.sin(a)
        c = base.lerp(top, 0.38 + 0.26 * k) + d * reach * 0.42
        kit.lathe(tiny, 'pomme_pin', c, -(UP * 0.9 + d * 0.3), [(0.007, 0.0, 0.0), (0.019, 0.018, 0.4), (0.013, 0.046, 0.8), (0.001, 0.064, 1.0)], 6)


def stand_on(x, z, sink=0.02):
    """Pied d'une plante sur la mousse, ou sur la peau."""
    hit = moss_surf.cast((x, 3.0, z), (x, 0.5, z)) or body_surf.cast((x, 3.0, z), (x, 0.5, z))
    return hit[0] - V((0, sink, 0)) if hit else V((x, 1.55, z))


fir(stand_on(0.165, 0.235), (0.232, 2.020, 0.350), 0.027, 8, 0.232, 1)
fir(stand_on(-0.235, 0.215), (-0.350, 1.925, 0.338), 0.023, 6, 0.200, 2)
fir(stand_on(-0.045, 0.315), (-0.070, 1.840, 0.465), 0.016, 5, 0.138, 3)
fir(stand_on(0.385, 0.075), (0.515, 1.800, 0.110), 0.013, 4, 0.120, 4)

# fougères
for cx, cz, size in ((0.02, 0.33, 0.11), (-0.37, 0.14, 0.095), (0.30, 0.24, 0.085)):
    hit = moss_surf.cast((cx, 3.0, cz), (cx, 0.5, cz))
    base = (hit[0] if hit else V((cx, 1.5, cz))) - V((0, 0.012, 0))
    for k in range(6):
        a = math.tau * k / 6 + cx * 9
        d = V((math.cos(a), 0.80, math.sin(a))).normalized()
        sc.frond(tiny, 'fougere', base, d, UP, size * rnd.uniform(1.0, 1.35), size * 0.62, 5, 0.55, 0.15, 1.0, 0.05)


def mushroom(base, up, height, radius, seed, cap='champi', dots=5):
    """Champignon dont les lamelles (ou tout le chapeau) luisent : se voit de nuit."""
    r = random.Random(seed)
    b, u = V(base), V(up).normalized()
    side = u.orthogonal().normalized()
    top = b + u * height + side * height * r.uniform(-0.2, 0.2)
    kit.tube(tiny, 'pied_champi', kit.curve([b - u * 0.015, b.lerp(top, 0.55) + side * height * 0.06, top], 5), [radius * 0.36, radius * 0.24, radius * 0.27], 5)
    axis = (u + V((r.uniform(-0.25, 0.25), 0, r.uniform(-0.25, 0.25)))).normalized()
    kit.lathe(batch, cap, top - axis * radius * 0.06, axis,
              [(radius * 0.9, -radius * 0.06, 1.0), (radius, radius * 0.06, 0.9), (radius * 0.86, radius * 0.32, 0.6), (radius * 0.55, radius * 0.52, 0.3), (0.001, radius * 0.62, 0.0)], 8)
    kit.lathe(tiny, 'lueur_ambre', top - axis * radius * 0.05, axis, [(radius * 0.86, -radius * 0.02, 1.0), (radius * 0.28, radius * 0.12, 0.0)], 7)
    for k in range(dots):
        a, d = r.uniform(0, math.tau), r.uniform(0.2, 0.75)
        w = axis.orthogonal().normalized()
        p = top + (w * math.cos(a) + axis.cross(w) * math.sin(a)) * radius * d + axis * radius * (0.56 - 0.42 * d * d)
        kit.spike(tiny, 'pois_champi', p - axis * radius * 0.02, p + axis * radius * 0.05, radius * r.uniform(0.07, 0.13), 4)


# champignons luisants sur l'épaule gauche et derrière la tête
for i, (x, z, h, r) in enumerate(((-0.41, 0.03, 0.075, 0.050), (-0.47, -0.03, 0.045, 0.034), (-0.36, -0.04, 0.038, 0.027),
                                  (0.10, 0.215, 0.052, 0.033), (0.135, 0.185, 0.032, 0.022))):
    p = stand_on(x, z, 0.008)
    mushroom(p, (x * 0.5, 1.0, z * 0.3), h, r, i + 3)

# sur le devant des épaules aussi : deux bouquets qu'on voit de face la nuit
for i, (x, y, h, r) in enumerate(((-0.300, 1.405, 0.055, 0.040), (-0.262, 1.345, 0.034, 0.028), (-0.332, 1.345, 0.028, 0.022),
                                  (0.418, 1.488, 0.044, 0.032), (0.395, 1.448, 0.028, 0.022))):
    hit = body_surf.cast((x, y, -3.0), (x, y, 0.0))
    mushroom(hit[0] - hit[1] * 0.006, (x * 0.3, 0.9, -0.55), h, r, 60 + i, 'lueur_champi', 3)

# une touffe de champignons luisants au creux du dos, pour le voir de loin la nuit
for i, (x, y, h, r) in enumerate(((0.17, 1.17, 0.060, 0.040), (0.23, 1.11, 0.036, 0.027), (0.11, 1.12, 0.030, 0.022))):
    hit = moss_surf.cast((x, y, 3.0), (x, y, 0.0)) or body_surf.cast((x, y, 3.0), (x, y, 0.0))
    mushroom(hit[0] - hit[1] * 0.006, (x * 0.3, 0.75, 0.66), h, r, 40 + i)

# polypores (amadou) qui sortent de la peau avec leur bourrelet
def bracket(x, y, z, size, seed):
    hit = body_surf.near((x, y, z))
    p, n = hit
    n2 = V((n.x, 0.0, n.z)).normalized()
    c = p + n2 * size * 0.30
    axis = (UP + n2 * 0.12).normalized()
    kit.lathe(batch, 'amadou', c, axis, [(0.001, -size * 0.20, 0.0), (size * 0.75, -size * 0.24, 0.1), (size * 1.02, -size * 0.09, 1.0),
                                         (size * 0.97, size * 0.02, 0.9), (size * 0.75, size * 0.18, 0.6), (size * 0.45, size * 0.28, 0.35),
                                         (0.001, size * 0.33, 0.12)], 11)
    kit.torus(batch, 'ecorce', p + n2 * 0.006 - V((0, size * 0.02, 0)), n2, size * 0.45, size * 0.10, 10, 5)


for x, y, z, size in ((-0.46, 1.27, 0.14, 0.085), (0.45, 1.14, 0.11, 0.070)):
    bracket(x, y, z, size, int(abs(x) * 100))

# un nid sur l'épaule de la bosse, avec deux œufs pâles
nest = stand_on(-0.155, 0.095, 0.004)
for i in range(10):
    a0 = rnd.uniform(0, math.tau)
    rr = rnd.uniform(0.055, 0.078)
    h = rnd.uniform(0.0, 0.032)
    pts = [nest + V((math.cos(a0 + k * 0.80) * rr * (1 + 0.1 * rnd.uniform(-1, 1)), h + rnd.uniform(-0.006, 0.006), math.sin(a0 + k * 0.80) * rr)) for k in range(5)]
    kit.tube(tiny, 'brindille', pts, [0.0050, 0.0058, 0.0022], 3, 1.0, rnd.uniform(0, 0.4), 1.0)
for ex, ez in ((-0.018, 0.008), (0.022, -0.012)):
    kit.ball(tiny, 'oeuf', nest + V((ex, 0.030, ez)), (0.022, 0.029, 0.022), 8, 6, axes=[(1, 0, 0), (0.2, 1, 0), (0, 0, 1)])

# =============================================================================
# Ceinture, pagne, baudrier, crâne, bourse
# =============================================================================
BELT_Y = 0.815


def around(y, a, off):
    p = body_surf.around(y, a)
    n = V((math.sin(a), 0, -math.cos(a)))
    return p + n * off


ring = [around(BELT_Y - 0.025 * math.cos(math.tau * i / 30), math.tau * i / 30, 0.016) for i in range(31)]
ring[-1] = ring[0]
for phase in (0.0, math.pi):
    pts = []
    for i, p in enumerate(ring):
        a = math.tau * i / 30
        n = V((math.sin(a), 0, -math.cos(a)))
        pts.append(p + n * math.cos(phase + i * 1.75) * 0.012 + UP * math.sin(phase + i * 1.75) * 0.016)
    kit.tube(batch, 'corde_sombre', pts, 0.0165, 5, 1.0, 0.0, 1.0)


def flap(mat, a0, a1, top_y, low_y, out, drop_noise, seed, rows=7, cols=8, curve_out=0.05):
    """Une peau cousue qui pend de la ceinture entre deux angles (0 = devant)."""
    r = random.Random(seed)
    jag = [r.uniform(-drop_noise, drop_noise) for _ in range(cols + 1)]
    grid = []
    for i in range(rows + 1):
        t = i / rows
        row = []
        for j in range(cols + 1):
            u = j / cols
            a = a0 + (a1 - a0) * u
            anchor = body_surf.around(BELT_Y - 0.012, a)
            n = V((math.sin(a), 0, -math.cos(a)))
            y = BELT_Y - 0.012 - t * (BELT_Y - low_y + jag[j] * (t ** 2))
            swell = math.sin(min(t * 1.1, 1.0) * math.pi * 0.5) * curve_out
            p = V((anchor.x, y, anchor.z)) + n * (out + swell + math.sin(u * math.tau * 2.3 + seed) * 0.008 * t)
            row.append(p)
        grid.append(row)
    stride = cols + 1
    verts = [p for row in grid for p in row]
    normals = []
    for i in range(rows + 1):
        for j in range(cols + 1):
            a = a0 + (a1 - a0) * j / cols
            normals.append(V((math.sin(a), 0, -math.cos(a))))
    n0 = len(verts)
    verts = verts + [p - n * 0.014 for p, n in zip(verts, normals)]
    faces = []
    for i in range(rows):
        for j in range(cols):
            q = (i * stride + j, i * stride + j + 1, (i + 1) * stride + j + 1, (i + 1) * stride + j)
            faces.append(q)
            faces.append(tuple(k + n0 for k in q[::-1]))
    border = [(0, j) for j in range(cols + 1)] + [(i, cols) for i in range(1, rows + 1)] + [(rows, j) for j in range(cols - 1, -1, -1)] + [(i, 0) for i in range(rows - 1, 0, -1)]
    for (i0, j0), (i1, j1) in zip(border, border[1:] + border[:1]):
        a, b = i0 * stride + j0, i1 * stride + j1
        faces.append((a, b, b + n0, a + n0))
    ob = kit.build('pan_%d' % seed, verts, faces, mat)
    # couture le long du bord bas et des côtés
    edge = [grid[i][0] for i in range(1, rows)] + [grid[rows - 1][j] for j in range(cols + 1)] + [grid[i][cols] for i in range(rows - 1, 0, -1)]
    for k in range(0, len(edge) - 1, 1):
        p0, p1 = edge[k].lerp(edge[k + 1], 0.25), edge[k].lerp(edge[k + 1], 0.75)
        a = a0 + (a1 - a0) * 0.5
        nn = V((math.sin(a), 0, -math.cos(a)))
        kit.tube(tiny, 'corde', [p0 + nn * 0.010, p1 + nn * 0.010], 0.0048, 3, 1.0, 0.6, 0.9)
    return ob, grid


front_flap, front_grid = flap('cuir_brun', -0.55, 0.55, BELT_Y, 0.46, 0.016, 0.085, 17, 6, 7, 0.055)
back_flap, back_grid = flap('cuir_brun', math.pi - 0.62, math.pi + 0.62, BELT_Y, 0.48, 0.016, 0.085, 23, 6, 7, 0.060)
# une pièce rapportée cousue sur le pan de devant
patch_pts = [front_grid[i][j] + V((0, 0, -0.010)) for i in (1, 3, 4) for j in (1, 2, 4)]
patch_mesh_verts = patch_pts + [p + V((0, 0, 0.012)) for p in patch_pts]
pf = []
for i in range(2):
    for j in range(2):
        q = (i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j)
        pf += [q, tuple(k + 9 for k in q[::-1])]
for a, b in ((0, 1), (1, 2), (2, 5), (5, 8), (8, 7), (7, 6), (6, 3), (3, 0)):
    pf.append((a, b, b + 9, a + 9))
patch = kit.build('piece_pan', patch_mesh_verts, pf, 'cuir_clair')
for k, (a, b) in enumerate(((0, 1), (1, 2), (2, 5), (5, 8), (8, 7), (7, 6), (6, 3), (3, 0))):
    for f in (0.3, 0.7):
        p = patch_mesh_verts[a].lerp(patch_mesh_verts[b], f)
        d = (patch_mesh_verts[b] - patch_mesh_verts[a]).normalized()
        across = d.cross(V((0, 0, -1))).normalized()
        kit.tube(tiny, 'corde', [p + across * 0.010 + V((0, 0, -0.004)), p - across * 0.010 + V((0, 0, -0.004))], 0.0038, 3, 1.0, 0.6, 0.9)

# lanières d'écorce tout autour
for i in range(20):
    a = math.tau * i / 20 + 0.05
    if abs(math.atan2(math.sin(a), math.cos(a))) < 0.62 or abs(math.atan2(math.sin(a - math.pi), math.cos(a - math.pi))) < 0.66:
        continue
    top = around(BELT_Y - 0.01 - 0.025 * math.cos(a), a, 0.020)
    n = V((math.sin(a), 0, -math.cos(a)))
    ln = rnd.uniform(0.18, 0.33)
    pts = kit.curve([top, top + n * 0.030 - UP * ln * 0.45, top + n * 0.050 - UP * ln + V((rnd.uniform(-0.02, 0.02), 0, rnd.uniform(-0.02, 0.02)))], 4)
    side = n.cross(UP).normalized()
    w = rnd.uniform(0.026, 0.040)
    verts, faces = [], []
    for k, q in enumerate(pts):
        ww = w * (1.0 - 0.55 * (k / 3) ** 2)
        verts += [q - side * ww, q + side * ww, q + side * ww * 0.8 - n * 0.012, q - side * ww * 0.8 - n * 0.012]
    for k in range(3):
        for j in range(4):
            l = (j + 1) % 4
            faces.append((k * 4 + j, k * 4 + l, (k + 1) * 4 + l, (k + 1) * 4 + j))
    faces += [(0, 1, 2, 3), (12, 13, 14, 15)]
    batch.add('lanieres', verts, faces, [min(1.0, k / 12) for k in range(16)])

# baudrier : de l'épaule droite à la hanche gauche, devant et derrière
def strap(points, width, seed):
    info = kit.ribbon(batch, 'cuir_clair', body_surf, points, width, 0.016, 0.003, 22)
    if seed == 1:
        sc.stitches(tiny, 'corde', info, width, 0.135, 0.0050)
        kit.studs(tiny, 'metal_bronze', info, 0.200, 0.016)
    return info


strap([(0.36, 1.47, -0.07), (0.26, 1.36, -0.27), (0.08, 1.26, -0.35), (-0.11, 1.11, -0.37), (-0.24, 0.98, -0.34), (-0.34, 0.87, -0.20)], 0.078, 1)
strap(BACK_STRAP, 0.072, 2)

# la pierre d'ambre, sertie dans des racines, sur la poitrine
amber_at = body_surf.near((-0.135, 1.095, -0.40))[0]
amber_n = body_surf.near(amber_at)[1]
amber_c = amber_at + amber_n * 0.040
u = V((0, 1, 0)).cross(amber_n).normalized()
w = amber_n.cross(u)
kit.ball(tiny, 'lueur_ambre_doux', amber_c, (0.037, 0.050, 0.026), 14, 10, axes=[u, w, amber_n])
kit.ball(tiny, 'reflet', amber_c + amber_n * 0.026 - u * 0.012 + w * 0.020, 0.0065, 5, 3)
for k, a in enumerate((math.pi * 0.20, math.pi * 0.68, math.pi * 1.22, math.pi * 1.74)):
    ringp = lambda ang, rr, out: amber_c + (u * math.cos(ang) + w * math.sin(ang)) * rr + amber_n * out
    kit.tube(tiny, 'racine_barbe', kit.curve([ringp(a - 0.3, 0.066, -0.040), ringp(a, 0.058, 0.000), ringp(a + 0.12, 0.049, 0.018), ringp(a + 0.22, 0.040, 0.024)], 7),
             [0.014, 0.011, 0.007, 0.002], 4, 1.0, 0.0, 1.0)
kit.torus(tiny, 'racine', amber_c - amber_n * 0.008, amber_n, 0.052, 0.012, 14, 5)

# un crâne de chèvre à la hanche, pendu à deux liens
skull_at = body_surf.around(0.71, 0.82) + V((0.020, 0, -0.050))
kit.skull(batch, skull_at, 0.060, (0.62, -0.05, -0.80), bone='os_crane', hole='noir_orbite', tooth='dent', horns=0.050, horn_mat='os_corne')
for dx in (-0.035, 0.035):
    kit.tube(tiny, 'corde', kit.curve([around(BELT_Y - 0.02, 0.82 + dx * 3, 0.03), skull_at + V((dx, 0.075, 0.0)), skull_at + V((dx * 0.8, 0.048, -0.005))], 7), 0.006, 5)

# une bourse de cuir à la hanche gauche
pc = body_surf.around(0.70, -1.05) + V((-0.050, 0, -0.025))
pouch_obs = [forme.ball(tuple(pc), (0.072, 0.085, 0.060)), forme.ball(tuple(pc + V((0, -0.030, 0))), (0.082, 0.060, 0.066)),
             forme.ball(tuple(pc + V((0, 0.062, 0))), (0.048, 0.022, 0.040))]
pouch = sc.skin('cuir_bourse', pouch_obs, 0.007, smooth=2)
forme.paint(pouch, kit.material('cuir_clair'))
kit.decimate(pouch, 260)
fl = sc.shell(pouch, lambda g, n: (sc.smoothstep(pc.y - 0.012, pc.y + 0.012, g[:, 1]) * sc.smoothstep(-0.2, 0.3, -n[:, 0])).astype(np.float32),
              0.009, 'cuir_brun', 'rabat', 30, 0.2, 3, 0.0050, 1, 150)
kit.spike(tiny, 'os', pc + V((-0.078, 0.020, -0.028)), pc + V((-0.082, -0.022, -0.030)), 0.011, 6, 0.3, 1.0)
kit.tube(tiny, 'corde', kit.curve([around(BELT_Y - 0.02, -0.95, 0.03), pc + V((0.0, 0.095, -0.01)), pc + V((0, 0.070, -0.02))], 7), 0.007, 5)

corps = [body, moss, front_flap, back_flap, patch, pouch, fl, beard] + brows + ears
big_c = batch.objects('c')
sc.shrink(big_c, 'c_os_crane', 540)
sc.shrink(big_c, 'c_os_corne', 200)
sc.shrink(big_c, 'c_noir_orbite', 110)
corps += big_c
small_c = tiny.objects('petit_c')
corps += small_c

# =============================================================================
# Bras (le même à gauche et à droite)
# =============================================================================
arm_vol = sc.balls([
    ((0.0, 0.005, 0.0), (0.168, 0.160, 0.170)),
    ((0.0, -0.070, -0.006), (0.140, 0.136, 0.148)),     # deltoïde
    ((0.0, -0.170, -0.022), (0.110, 0.135, 0.120)),     # biceps
    ((0.0, -0.195, 0.030), (0.098, 0.135, 0.096)),      # triceps
    ((0.0, -0.335, 0.012), (0.098, 0.105, 0.100)),      # coude
    ((0.0, -0.425, -0.006), (0.134, 0.122, 0.134)),     # masse de l'avant-bras
    ((0.0, -0.495, -0.008), (0.122, 0.118, 0.122)),
])
arm_vol += sc.chain([(0.0, -0.50, -0.004, 0.112, 0.100, 0.112), (0.0, -0.59, 0.014, 0.092, 0.072, 0.094)], 5)
hand_vol, nails, knuckles = sc.fist(0.036, 0.074)
arm = sc.skin('derme_bras', arm_vol + hand_vol, 0.0062, smooth=3)
forme.paint(arm, kit.material('derme_bras'))
ARM_LINES = []
for side in (-1, 1):
    # sillon entre biceps et triceps, puis muscles de l'avant-bras
    ARM_LINES.append(([V((side * 0.14, -0.09, -0.02)), V((side * 0.125, -0.20, 0.0)), V((side * 0.11, -0.30, 0.02))], 0.022, 0.010))
    ARM_LINES.append(([V((side * 0.11, -0.36, -0.08)), V((side * 0.09, -0.45, -0.11)), V((side * 0.05, -0.55, -0.10))], 0.020, 0.009))
    ARM_LINES.append(([V((side * 0.13, -0.38, 0.04)), V((side * 0.12, -0.47, 0.06)), V((side * 0.08, -0.56, 0.06))], 0.018, 0.008))
    # pli du deltoïde
    ARM_LINES.append(([V((side * 0.04, -0.155, -0.15)), V((side * 0.11, -0.12, -0.10)), V((side * 0.15, -0.06, 0.01))], 0.022, 0.010))
ARM_LINES.append(([V((-0.09, -0.335, -0.09)), V((0.0, -0.350, -0.11)), V((0.09, -0.335, -0.09))], 0.012, 0.007))
ARM_LINES.append(([V((-0.08, -0.365, -0.09)), V((0.0, -0.382, -0.11)), V((0.08, -0.365, -0.09))], 0.010, 0.005))
arm_surf = kit.Surface(arm)
arm_snap = []
for pts, width, depth in ARM_LINES:
    line = arm_surf.line(pts, 18)
    kit.groove(arm, line, width, depth, depth * 0.35)
    arm_snap.append(line)
sc.warts(arm, [((0.12, -0.13, -0.05), 0.019), ((0.13, -0.17, -0.03), 0.011), ((-0.11, -0.45, -0.07), 0.015),
               ((0.09, -0.52, 0.07), 0.012), ((-0.12, -0.20, 0.06), 0.014), ((0.0, -0.42, 0.14), 0.020)])
kit.noise_skin(arm, 15, 0.0034, 12)
kit.noise_skin(arm, 46, 0.0012, 13)
kit.decimate(arm, 2200)
arm_surf = kit.Surface(arm)

arm_moss = sc.shell(arm, lambda g, n: (sc.smoothstep(0.30, 0.70, n[:, 1]) * sc.smoothstep(-0.07, 0.03, g[:, 1]) * sc.smoothstep(0.40, 0.52, painter.fbm(g, 9, 3, 31))).astype(np.float32),
                    0.030, 'mousse', 'mousse_bras', 22, 0.7, 9, 0.0085, 1, 400)
for p, n in sc.scatter(arm_moss, lambda g, n: sc.smoothstep(-0.1, 0.5, n[:, 1]).astype(np.float32), 34, 6, 0.028):
    kit.spike(tiny, 'mousse', p - n * 0.006, p + n * rnd.uniform(0.014, 0.028) + V((rnd.uniform(-1, 1), rnd.uniform(-0.3, 1), rnd.uniform(-1, 1))) * 0.009,
              rnd.uniform(0.006, 0.009), 3, 0.1, 1.0)
for i, (p, n) in enumerate(sc.scatter(arm_moss, lambda g, n: sc.smoothstep(0.08, -0.04, g[:, 1]).astype(np.float32), 10, 18, 0.045)):
    sc.hanging(tiny, 'lichen', p - n * 0.006, rnd.uniform(0.07, 0.17), rnd.uniform(0.008, 0.011), n * 0.03, 0.012, i + 60, 3, 4)
# mèches de poil au coude
for k in range(7):
    a = -0.9 + 1.8 * k / 6
    p, n = arm_surf.near((0.14 * math.sin(a), -0.37, 0.14 * math.cos(a)))
    kit.tuft(tiny, 'lichen', p - n * 0.004, (n + V((0, -0.8, 0.3))).normalized(), rnd.uniform(0.05, 0.10), 0.009, 0.7, 3, 3, 0.6, 0.0, 0.8)

# brassard de cuir à lacets sur l'avant-bras
for yy, w in ((-0.462, 0.050), (-0.510, 0.046)):
    loop = [(0.20 * math.sin(a), yy, 0.012 - 0.20 * math.cos(a)) for a in [math.tau * i / 12 for i in range(13)]]
    info = kit.ribbon(batch, 'cuir_clair', arm_surf, loop, w, 0.010, 0.004, 24)
    sc.stitches(tiny, 'corde', info, w, 0.095, 0.0040)
for k in range(5):
    a = -0.75 + 0.375 * k
    p0, n0 = arm_surf.near((0.20 * math.sin(a), -0.448, -0.20 * math.cos(a)))
    p1, n1 = arm_surf.near((0.20 * math.sin(a + 0.38), -0.522, -0.20 * math.cos(a + 0.38)))
    p2, n2 = arm_surf.near((0.20 * math.sin(a - 0.38), -0.522, -0.20 * math.cos(a - 0.38)))
    pm, nm = arm_surf.near((0.20 * math.sin(a + 0.19), -0.485, -0.20 * math.cos(a + 0.19)))
    kit.tube(tiny, 'cuir_brin', [p0 + n0 * 0.018, pm + nm * 0.022, p1 + n1 * 0.018], 0.0042, 3, 1.0, 0.2, 0.9)
# poignet : une tresse de fibres
for phase in (0.0, math.pi):
    pts = []
    for i in range(23):
        a = math.tau * i / 22
        p, n = arm_surf.near((0.16 * math.sin(a), -0.560, 0.012 - 0.16 * math.cos(a)))
        pts.append(p + n * (0.012 + 0.007 * math.cos(phase + i * 1.5)) + UP * math.sin(phase + i * 1.5) * 0.011)
    kit.tube(batch, 'corde', pts, 0.0105, 5)
for base, tip, r in nails:
    sc.claw(tiny, 'corne', base, tip, r, 0.006, 6)

arm_objs = [arm, arm_moss] + batch.objects('a')
small_a = tiny.objects('petit_a')
arm_objs += small_a

# =============================================================================
# Jambe (la même à gauche et à droite)
# =============================================================================
leg_vol = sc.balls([
    ((0.0, -0.030, 0.0), (0.170, 0.150, 0.176)),
    ((0.0, -0.165, -0.004), (0.150, 0.142, 0.156)),
    ((0.0, -0.305, -0.022), (0.122, 0.112, 0.128)),
    ((0.0, -0.420, 0.016), (0.128, 0.128, 0.136)),
    ((0.0, -0.525, 0.012), (0.110, 0.100, 0.114)),
])
leg_vol += sc.chain([(0.0, -0.53, 0.012, 0.108, 0.09, 0.112), (0.0, -0.625, -0.005, 0.104, 0.068, 0.116)], 4)
foot_vol, toe_nails = sc.foot(3, 1.0, 1.0, -0.705)
leg = sc.skin('derme_jambe', leg_vol + foot_vol, 0.0065, smooth=3)
forme.paint(leg, kit.material('derme_jambe'))
LEG_LINES = [([V((-0.09, -0.262, -0.12)), V((0.0, -0.250, -0.15)), V((0.09, -0.262, -0.12))], 0.012, 0.004),
             ([V((-0.08, -0.390, -0.11)), V((0.0, -0.400, -0.14)), V((0.08, -0.390, -0.11))], 0.010, 0.004),
             ([V((0.14, -0.06, 0.06)), V((0.12, -0.20, 0.12)), V((0.09, -0.31, 0.11))], 0.020, 0.008),
             ([V((-0.14, -0.06, 0.06)), V((-0.12, -0.20, 0.12)), V((-0.09, -0.31, 0.11))], 0.020, 0.008),
             ([V((0.045, -0.655, -0.14)), V((0.052, -0.650, -0.22))], 0.010, 0.008),
             ([V((-0.045, -0.655, -0.14)), V((-0.052, -0.650, -0.22))], 0.010, 0.008)]
leg_surf = kit.Surface(leg)
for pts, width, depth in LEG_LINES:
    kit.groove(leg, leg_surf.line(pts, 16), width, depth, depth * 0.35)
sc.warts(leg, [((0.11, -0.10, -0.11), 0.018), ((-0.09, -0.44, -0.10), 0.014), ((0.10, -0.50, 0.04), 0.012)])
sc.warts(leg, [((0.0, -0.325, -0.16), 0.072)], 0.55)   # rotule
kit.noise_skin(leg, 15, 0.0036, 15)
kit.noise_skin(leg, 46, 0.0012, 16)
kit.decimate(leg, 1550)
leg_surf = kit.Surface(leg)
leg_moss = sc.shell(leg, lambda g, n: (sc.smoothstep(0.45, 0.85, n[:, 1]) * sc.smoothstep(-0.57, -0.61, g[:, 1]) * sc.smoothstep(0.42, 0.55, painter.fbm(g, 10, 3, 41))).astype(np.float32),
                    0.016, 'mousse', 'mousse_pied', 24, 0.6, 9, 0.0065, 1, 180)
if leg_moss:
    for p, n in sc.scatter(leg_moss, lambda g, n: sc.smoothstep(0.0, 0.6, n[:, 1]).astype(np.float32), 10, 7, 0.030):
        kit.spike(tiny, 'mousse', p - n * 0.004, p + n * rnd.uniform(0.012, 0.022), rnd.uniform(0.005, 0.008), 3, 0.1, 1.0)
# bande de cuir sous le genou et au-dessus de la cheville, reliées par des lanières croisées
def leg_at(a, y):
    return leg_surf.near((0.20 * math.sin(a), y, -0.20 * math.cos(a)))


for y, w in ((-0.385, 0.040), (-0.560, 0.038)):
    loop = [(0.20 * math.sin(a), y, -0.20 * math.cos(a)) for a in [math.tau * i / 10 for i in range(11)]]
    info = kit.ribbon(batch, 'cuir_clair', leg_surf, loop, w, 0.009, 0.004, 22)
    sc.stitches(tiny, 'corde', info, w, 0.11, 0.0038)
for k in range(6):
    a = math.tau * k / 6
    for d in (-1, 1):
        pts = []
        for i in range(5):
            f = i / 4
            p, n = leg_at(a + d * 0.55 * f, -0.400 - 0.150 * f)
            pts.append(p + n * (0.007 + 0.002 * d))
        kit.tube(batch, 'cuir_brin', pts, 0.0055, 3)
for k in range(6):
    a = -1.4 + 2.8 * k / 5
    p, n = leg_surf.near((0.18 * math.sin(a), -0.565, 0.18 * math.cos(a)))
    kit.tuft(tiny, 'lichen', p, (n + V((0, -0.9, 0))).normalized(), rnd.uniform(0.05, 0.09), 0.009, 0.3, 3, 3, 0.6, 0.0, 0.8)
for base, tip, r in toe_nails:
    sc.claw(tiny, 'corne', base, tip, r, 0.010, 6)

leg_objs = [leg] + ([leg_moss] if leg_moss else []) + batch.objects('l')
small_l = tiny.objects('petit_l')
leg_objs += small_l

marks = beard_marks + brow_marks
# --- Peinture de la peau ------------------------------------------------------
DERME = ['derme']
for s in SIDES:
    e = eye_at(s)
    marks.append({'type': 'patch', 'on': DERME, 'center': (e.x, e.y + 0.004, -0.34), 'radius': 0.062, 'color': (76, 60, 38), 'soft': 0.85, 'opacity': 0.36, 'squash': (1.15, 0.85, 1.0)})
    marks.append({'type': 'patch', 'on': DERME, 'center': (s * 0.125, 1.555, -0.33), 'radius': 0.055, 'color': (150, 106, 70), 'soft': 0.9, 'opacity': 0.42})
    marks.append({'type': 'patch', 'on': DERME, 'center': (s * 0.32, 1.585, -0.082), 'radius': 0.085, 'color': (150, 104, 78), 'soft': 0.9, 'opacity': 0.55, 'squash': (1.4, 0.8, 1.0)})
    marks.append({'type': 'patch', 'on': DERME, 'center': (s * 0.445, 1.555, -0.05), 'radius': 0.05, 'color': (86, 60, 40), 'soft': 0.8, 'opacity': 0.55})
marks += [
    {'type': 'patch', 'on': DERME, 'center': (0.0, 1.548, -0.50), 'radius': 0.085, 'color': (150, 92, 64), 'soft': 0.9, 'opacity': 0.55},
    {'type': 'patch', 'on': DERME, 'center': (0.0, 1.452, -0.325), 'radius': 0.115, 'color': (52, 22, 18), 'soft': 0.3, 'opacity': 0.95, 'squash': (1.2, 0.20, 0.72), 'ragged': 0.1},
    {'type': 'stripe', 'on': DERME, 'line': kit.curve(lip_up, 24), 'width': 0.015, 'color': (112, 68, 54), 'opacity': 0.72, 'taper': 0.5},
    {'type': 'stripe', 'on': DERME, 'line': kit.curve(lip_low, 24), 'width': 0.022, 'color': (122, 76, 58), 'opacity': 0.70, 'taper': 0.5},
    {'type': 'speckle', 'on': DERME, 'color': (66, 58, 34), 'scale': 34, 'size': 0.22, 'amount': 0.22, 'opacity': 0.55, 'center': (0, 1.35, 0.15), 'radius': 0.75},
    {'type': 'speckle', 'on': DERME, 'color': (160, 142, 96), 'scale': 55, 'size': 0.20, 'amount': 0.16, 'opacity': 0.42},
    {'type': 'speckle', 'on': DERME, 'color': (102, 58, 36), 'scale': 8, 'size': 0.55, 'amount': 0.22, 'opacity': 0.30},
    {'type': 'growth', 'on': DERME, 'color': (78, 102, 36), 'color2': (130, 152, 56), 'amount': 0.56, 'up': 0.55, 'scale': 9, 'center': (0.0, 1.42, 0.24), 'radius': 0.62, 'opacity': 0.75},
    {'type': 'growth', 'on': DERME, 'color': (158, 172, 128), 'color2': (192, 200, 156), 'amount': 0.30, 'up': 0.2, 'scale': 16, 'center': (0.30, 1.30, -0.05), 'radius': 0.36, 'opacity': 0.55},
    {'type': 'growth', 'on': DERME, 'color': (158, 172, 128), 'color2': (192, 200, 156), 'amount': 0.28, 'up': 0.2, 'scale': 17, 'center': (-0.20, 0.90, 0.20), 'radius': 0.40, 'opacity': 0.55},
    {'type': 'patch', 'on': DERME, 'center': (0.0, 0.93, -0.40), 'radius': 0.052, 'color': (72, 56, 36), 'soft': 0.8, 'opacity': 0.65},
]
marks += [
    {'type': 'growth', 'on': ['mousse'], 'color': (138, 156, 100), 'color2': (172, 182, 132), 'amount': 0.22, 'up': 0.1, 'scale': 8, 'seed': 71, 'opacity': 0.72},
    {'type': 'growth', 'on': ['mousse'], 'color': (64, 46, 24), 'color2': (96, 68, 34), 'amount': 0.25, 'up': -0.2, 'scale': 6, 'seed': 88, 'opacity': 0.70},
]
marks += [
    {'type': 'growth', 'on': DERME, 'color': (96, 110, 76), 'color2': (138, 150, 112), 'amount': 0.55, 'up': -0.6, 'scale': 30, 'grain': 120, 'center': (0.0, 1.325, -0.32), 'radius': 0.11, 'opacity': 0.7},
]
scar_line = body_surf.line([(0.30, 1.085, -0.20), (0.22, 1.02, -0.32), (0.13, 0.99, -0.38), (0.07, 0.93, -0.40)], 20)
marks += [
    {'type': 'patch', 'on': DERME, 'center': (0.0, 1.57, -0.40), 'radius': 0.16, 'color': (156, 128, 82), 'soft': 0.9, 'opacity': 0.34, 'squash': (1.0, 1.0, 1.0), 'ragged': 0.25},
    {'type': 'scar', 'on': DERME, 'line': scar_line, 'width': 0.008, 'color': (158, 118, 92), 'taper': 0.7, 'ragged': 0.3, 'stitches': 0.034, 'thread': (52, 30, 20), 'opacity': 0.9},
]
for p, r in placed_warts:
    marks.append({'type': 'patch', 'on': DERME, 'center': tuple(p), 'radius': r * 1.0, 'color': (150, 112, 74), 'soft': 0.6, 'opacity': 0.55, 'ragged': 0.2})
for tag, line in snapped:
    if tag in ('front', 'patte', 'cerne', 'pli_nez', 'joue', 'menton', 'ventre', 'cou'):
        marks.append({'type': 'stripe', 'on': DERME, 'line': line, 'width': 0.0062 if tag in ('front', 'patte') else 0.009,
                      'color': (72, 58, 36), 'opacity': 0.52, 'taper': 0.9, 'ragged': 0.5})
    if tag in ('echine', 'omoplate', 'flanc', 'pec', 'sternum'):
        marks.append({'type': 'stripe', 'on': DERME, 'line': line, 'width': 0.012, 'color': (78, 66, 40), 'opacity': 0.35, 'taper': 0.9, 'ragged': 0.6})
for line in arm_snap:
    marks.append({'type': 'stripe', 'on': ['derme_bras'], 'line': line, 'width': 0.007, 'color': (72, 58, 36), 'opacity': 0.45, 'taper': 0.9, 'ragged': 0.5})
for k_pos in knuckles:
    marks.append({'type': 'patch', 'on': ['derme_bras'], 'center': tuple(k_pos), 'radius': 0.030, 'color': (166, 142, 98), 'soft': 0.8, 'opacity': 0.5})

LIMBS = ['derme_bras', 'derme_jambe']
marks += [
    {'type': 'growth', 'on': ['derme_bras'], 'color': (70, 94, 32), 'color2': (122, 144, 52), 'amount': 0.48, 'up': 0.45, 'scale': 10, 'above': -0.30, 'opacity': 0.8},
    {'type': 'growth', 'on': LIMBS, 'color': (150, 164, 120), 'color2': (190, 198, 154), 'amount': 0.28, 'up': 0.0, 'scale': 17, 'opacity': 0.5},
    {'type': 'speckle', 'on': LIMBS, 'color': (102, 58, 36), 'scale': 8, 'size': 0.55, 'amount': 0.22, 'opacity': 0.30},
    {'type': 'speckle', 'on': LIMBS, 'color': (160, 142, 96), 'scale': 55, 'size': 0.20, 'amount': 0.16, 'opacity': 0.42},
    {'type': 'speckle', 'on': LIMBS, 'color': (66, 58, 34), 'scale': 34, 'size': 0.22, 'amount': 0.22, 'opacity': 0.55},
    # coudes et genoux plus sombres, plante du pied terreuse
    {'type': 'patch', 'on': ['derme_bras'], 'center': (0.0, -0.355, 0.08), 'radius': 0.11, 'color': (70, 52, 30), 'soft': 0.9, 'opacity': 0.55},
    {'type': 'patch', 'on': ['derme_jambe'], 'center': (0.0, -0.31, -0.13), 'radius': 0.11, 'color': (138, 112, 74), 'soft': 0.9, 'opacity': 0.55},
    {'type': 'patch', 'on': ['derme_jambe'], 'center': (0.0, -0.70, -0.08), 'radius': 0.30, 'color': (66, 48, 30), 'soft': 0.6, 'opacity': 0.7, 'squash': (1.0, 0.22, 1.2)},
]

recipes = {
    'derme': {'kind': 'skin', 'low': (82, 86, 50), 'high': (138, 138, 86), 'scale': 5.0, 'spots': 22, 'belly': (0.82, 1.30, (186, 166, 112)), 'seed': 3},
    'derme_bras': {'kind': 'skin', 'low': (80, 84, 48), 'high': (134, 134, 83), 'scale': 5.0, 'spots': 22, 'seed': 4},
    'derme_jambe': {'kind': 'skin', 'low': (78, 82, 46), 'high': (130, 130, 80), 'scale': 5.0, 'spots': 22, 'seed': 5},
    'oeil': {'kind': 'flat', 'low': (34, 20, 8), 'high': (70, 40, 14)},
    'lueur_oeil': {'kind': 'glow', 'low': (255, 168, 28), 'high': (255, 224, 110)},
    'noir': {'kind': 'flat', 'low': (14, 8, 4), 'high': (28, 18, 12)},
    'reflet': {'kind': 'glow', 'low': (255, 246, 224), 'high': (255, 252, 240)},
    'langue': {'kind': 'gradient', 'low': (104, 46, 40), 'high': (142, 70, 58)},
    'ivoire': {'kind': 'bone', 'low': (138, 102, 58), 'high': (218, 198, 148), 'bands': 0.22, 'count': 26},
    'corne': {'kind': 'bone', 'low': (58, 46, 30), 'high': (170, 146, 104), 'bands': 0.28, 'count': 34},
    'metal_bronze': {'kind': 'metal', 'low': (120, 82, 40), 'high': (206, 160, 84), 'rust': ((72, 112, 88), 0.30)},
    'lichen': {'kind': 'fur', 'low': (68, 86, 58), 'high': (112, 132, 92), 'tip': (168, 182, 140)},
    'sourcil': {'kind': 'fur', 'low': (52, 56, 34), 'high': (92, 98, 64), 'tip': (124, 126, 90)},
    'barbe_lichen': {'kind': 'fur', 'low': (70, 74, 46), 'high': (118, 122, 80), 'tip': (148, 146, 100)},
    'racine': {'kind': 'wood', 'low': (44, 28, 16), 'high': (112, 82, 50), 'axis': 1},
    'racine_barbe': {'kind': 'wood', 'low': (30, 24, 14), 'high': (76, 62, 38), 'axis': 1},
    'mousse': {'kind': 'moss', 'low': (30, 50, 18), 'high': (88, 112, 34), 'tip': (146, 160, 62)},
    'ecorce': {'kind': 'wood', 'low': (50, 34, 22), 'high': (112, 82, 52), 'axis': 1},
    'sapin': {'kind': 'gradient', 'low': (10, 30, 28), 'high': (96, 146, 76), 'scale': 22},
    'pomme_pin': {'kind': 'bone', 'low': (58, 36, 20), 'high': (150, 108, 66), 'bands': 0.4, 'count': 30},
    'fougere': {'kind': 'gradient', 'low': (44, 82, 34), 'high': (138, 170, 62)},
    'champi': {'kind': 'gradient', 'low': (150, 58, 22), 'high': (232, 140, 50)},
    'lueur_champi': {'kind': 'gradient', 'low': (118, 44, 8), 'high': (214, 112, 30)},
    'pied_champi': {'kind': 'gradient', 'low': (168, 150, 110), 'high': (232, 218, 182)},
    'pois_champi': {'kind': 'flat', 'low': (220, 206, 170), 'high': (246, 238, 210)},
    'lueur_ambre': {'kind': 'glow', 'low': (255, 150, 22), 'high': (255, 208, 76)},
    'lueur_ambre_doux': {'kind': 'gradient', 'low': (86, 30, 3), 'high': (206, 108, 16)},
    'amadou': {'kind': 'bone', 'low': (104, 54, 26), 'high': (226, 166, 92), 'bands': 0.50, 'count': 22},
    'brindille': {'kind': 'wood', 'low': (80, 56, 32), 'high': (170, 134, 82), 'axis': 0},
    'oeuf': {'kind': 'flat', 'low': (150, 182, 178), 'high': (206, 224, 208)},
    'corde': {'kind': 'cloth', 'low': (124, 100, 58), 'high': (186, 162, 104), 'weave': 240},
    'corde_sombre': {'kind': 'cloth', 'low': (92, 70, 40), 'high': (140, 112, 68), 'weave': 220},
    'cuir_brin': {'kind': 'leather', 'low': (70, 44, 26), 'high': (130, 90, 56)},
    'cuir_brun': {'kind': 'leather', 'low': (56, 34, 20), 'high': (106, 72, 44)},
    'cuir_clair': {'kind': 'leather', 'low': (106, 74, 42), 'high': (166, 124, 78)},
    'lanieres': {'kind': 'wood', 'low': (72, 50, 30), 'high': (150, 116, 74), 'axis': 1},
    'os': {'kind': 'bone', 'low': (166, 148, 108), 'high': (232, 220, 182)},
    'os_crane': {'kind': 'bone', 'low': (158, 140, 102), 'high': (232, 220, 182)},
    'noir_orbite': {'kind': 'flat', 'low': (18, 12, 8), 'high': (38, 28, 18)},
    'dent': {'kind': 'bone', 'low': (170, 150, 108), 'high': (236, 224, 188)},
    'os_corne': {'kind': 'bone', 'low': (70, 52, 34), 'high': (168, 140, 96), 'bands': 0.34, 'count': 36},
}
SMALL = small_c + small_a + small_l
FACE_BOOST = [('derme_corps', lambda c: (c[:, 1] > 1.34) & (c[:, 2] < -0.09) & (np.abs(c[:, 0]) < 0.26), 1.75),
              ('oreille', lambda c: np.ones(len(c), bool), 1.35)]
sc.finish({'troll_corps': corps, 'troll_bras': arm_objs, 'troll_jambe': leg_objs}, 'monstres', recipes, marks,
          small=SMALL, boost=FACE_BOOST)

# =============================================================================
# Massue : un jeune sapin déraciné qui serre un rocher
# =============================================================================
forme.clear()
batch, tiny = sc.Batch(), sc.Batch()
rnd = random.Random(29)

trunk_obs = [sc.curve_tube('ecorce_massue', [(0, -0.245, 0), (0.0, 0.10, 0), (0.004, 0.55, -0.004), (-0.006, 0.90, 0.006), (0.0, 1.14, 0.0)],
                          [0.042, 0.047, 0.060, 0.076, 0.088], 16, 1.0, 40)]
trunk_obs += sc.balls([((0.052, 0.72, 0.012), (0.030, 0.050, 0.030)), ((-0.048, 0.92, -0.020), (0.034, 0.048, 0.034)),
                      ((0.018, 0.52, 0.050), (0.026, 0.036, 0.026)), ((0.0, -0.245, 0.0), (0.060, 0.048, 0.060)),
                      ((-0.030, 1.08, 0.050), (0.040, 0.045, 0.040))])
for a, y, reach in ((0.5, 0.62, 0.085), (2.6, 0.82, 0.10), (4.4, 0.96, 0.09)):
    d = V((math.cos(a), 0, math.sin(a)))
    trunk_obs.append(sc.curve_tube('ecorce_massue', [d * 0.02 + V((0, y, 0)), d * reach * 0.75 + V((0, y + 0.035, 0)), d * reach * 1.35 + V((0, y + 0.085, 0))],
                                   [0.034, 0.024, 0.017], 10, 1.0, 14))
trunk = sc.skin('bois_tronc', trunk_obs, 0.0065, smooth=1)
forme.paint(trunk, kit.material('ecorce_massue'))
bark_lines = []
for k in range(9):
    a = math.tau * k / 9 + 0.3
    bark_lines.append([V((math.cos(a + 0.5 * t) * 0.10, -0.18 + 1.30 * t, math.sin(a + 0.5 * t) * 0.10)) for t in (0, 0.25, 0.5, 0.75, 1.0)])
sc.grooves(trunk, bark_lines, 0.012, 0.009)
kit.noise_skin(trunk, 24, 0.004, 17)
kit.decimate(trunk, 880)
trunk_surf = kit.Surface(trunk)

# cassures claires au bout des branches
for a, y, reach in ((0.5, 0.62, 0.085), (2.6, 0.82, 0.10), (4.4, 0.96, 0.09)):
    d = V((math.cos(a), 0, math.sin(a)))
    end = d * reach * 1.35 + V((0, y + 0.085, 0))
    for k in range(5):
        off = V((rnd.uniform(-0.011, 0.011), rnd.uniform(-0.011, 0.011), rnd.uniform(-0.011, 0.011)))
        kit.spike(tiny, 'bois_clair', end + off - d * 0.006, end + off + d * rnd.uniform(0.018, 0.045) + V((0, rnd.uniform(0.01, 0.03), 0)), 0.010, 4, 0.2, 1.0)

# le rocher : facettes franches
rock = forme.ball((0.0, 1.315, 0.0), (0.170, 0.190, 0.165), detail=4)
g, n = kit.coords(rock), kit.normals(rock)
d1, d2, ident = painter.voronoi(g, 9.0, 12)
g += n * ((ident - 0.45) * 0.055)[:, None]
kit.set_coords(rock, g)
kit.noise_skin(rock, 17, 0.006, 19)
forme.paint(rock, kit.material('roche'))
kit.decimate(rock, 560)
rock_surf = kit.Surface(rock)

# racines : elles partent du haut du tronc, enlacent le rocher et se referment dessus
for k in range(6):
    a = math.tau * k / 6 + 0.25
    d = V((math.cos(a), 0, math.sin(a)))
    twist = V((-d.z, 0, d.x))
    pts = [V((0, 1.02, 0)) + d * 0.050, V((0, 1.15, 0)) + d * 0.168 + twist * 0.025, V((0, 1.31, 0)) + d * 0.200 + twist * 0.062,
           V((0, 1.45, 0)) + d * 0.125 + twist * 0.095, V((0, 1.515, 0)) + d * 0.030 + twist * 0.085]
    path = [rock_surf.near(q)[0] + rock_surf.near(q)[1] * 0.020 if i > 3 else q for i, q in enumerate(kit.curve(pts, 12))]
    kit.tube(batch, 'racine', path, [0.050, 0.044, 0.034, 0.024, 0.013, 0.005], 5, 1.0, 0.0, 1.0, 1.0, 0.10)
    if k % 2 == 0:
        q = path[5]
        kit.tube(batch, 'racine', kit.curve([q, q + d * 0.040 + twist * 0.055 + V((0, 0.010, 0)), q + d * 0.012 + twist * 0.115 + V((0, 0.052, 0))], 6),
                 [0.018, 0.011, 0.003], 5)
    # radicelles qui pendent sous la motte
    q = V((0, 1.07, 0)) + d * 0.090
    kit.tube(tiny, 'racine', kit.curve([q, q + d * 0.070 + V((0, -0.020, 0)), q + d * 0.090 + V((0, -0.100, 0)) + twist * 0.035], 5), [0.015, 0.008, 0.002], 4)
rock_moss = sc.shell(rock, lambda g, n: (sc.smoothstep(0.35, 0.8, n[:, 1]) * sc.smoothstep(0.40, 0.55, painter.fbm(g, 12, 3, 61))).astype(np.float32),
                     0.018, 'mousse', 'mousse_roc', 25, 0.7, 9, 0.006, 1, 340)
for p, n in sc.scatter(rock_moss, lambda g, n: sc.smoothstep(-0.2, 0.6, n[:, 1]).astype(np.float32), 24, 9, 0.028):
    kit.spike(tiny, 'mousse', p - n * 0.004, p + n * rnd.uniform(0.012, 0.028), rnd.uniform(0.005, 0.009), 3, 0.1, 1.0)
for i in range(7):
    a = rnd.uniform(0, math.tau)
    q = V((math.cos(a) * 0.17, rnd.uniform(1.10, 1.22), math.sin(a) * 0.17))
    sc.hanging(tiny, 'lichen', q, rnd.uniform(0.09, 0.20), rnd.uniform(0.008, 0.011), (math.cos(a) * 0.02, 0, math.sin(a) * 0.02), 0.012, i, 3, 4)

# résine d'ambre qui luit dans les blessures de l'écorce
for a, y, r in ((1.6, 0.76, 0.015), (3.9, 0.66, 0.012)):
    p, n = trunk_surf.near((math.cos(a) * 0.12, y, math.sin(a) * 0.12))
    kit.ball(tiny, 'lueur_ambre_doux', p + n * r * 0.20, (r * 0.60, r * 1.8, r * 0.60), 6, 4)

for k, (a, y, h, r) in enumerate(((5.5, 1.40, 0.050, 0.038), (5.9, 1.33, 0.032, 0.026), (2.2, 1.42, 0.040, 0.030), (3.3, 1.24, 0.030, 0.024))):
    d = V((math.cos(a), 0.0, math.sin(a)))
    q, n = rock_surf.near(V((0, y, 0)) + d * 0.22)
    mushroom(q - n * 0.006, n + UP * 0.5, h, r, 80 + k, 'lueur_champi', 3)

# poignée : lanière de cuir en spirale, cordes en bouts
wrap = []
for i in range(71):
    t = i / 70
    a = math.tau * 8.0 * t
    y = -0.19 + 0.40 * t
    r = 0.048 + 0.005 * t
    wrap.append(V((math.cos(a) * r, y, math.sin(a) * r)))
kit.tube(batch, 'cuir_brun', wrap[::1], 0.0135, 3, 0.6)
for y, r in ((-0.205, 0.058), (0.228, 0.060)):
    kit.torus(batch, 'corde', (0, y, 0), (0, 1, 0), r, 0.016, 14, 6)
for k in range(5):  # un brin de cuir qui pend du bout
    a = k * 1.1
    sc.hanging(tiny, 'cuir_brin', (math.cos(a) * 0.045, -0.225, math.sin(a) * 0.045), 0.10, 0.008, (math.cos(a) * 0.04, 0, math.sin(a) * 0.04), 0.008, k, 3, 3)
# un anneau de fer forgé autour du haut du tronc
for y in (1.02, 0.985):
    kit.torus(batch, 'metal_fer', (0, y, 0), (0, 1, 0), 0.096, 0.011, 14, 5)
for k in range(5):
    a = math.tau * k / 5
    kit.rivet(tiny, 'metal_fer', V((math.cos(a) * 0.106, 1.003, math.sin(a) * 0.106)), (math.cos(a), 0, math.sin(a)), 0.014)

club_objs = [trunk, rock, rock_moss] + batch.objects('m')
small_m = tiny.objects('petit_m')
club_objs += small_m
sc.lay(club_objs)
club_marks = [{'type': 'growth', 'on': ['ecorce_massue'], 'color': (60, 84, 28), 'color2': (108, 132, 46), 'amount': 0.22, 'up': 0.6, 'scale': 8, 'opacity': 0.85},
              {'type': 'growth', 'on': ['roche'], 'color': (158, 172, 130), 'color2': (198, 204, 166), 'amount': 0.34, 'up': 0.0, 'scale': 13, 'opacity': 0.8},
              {'type': 'speckle', 'on': ['ecorce_massue'], 'color': (150, 160, 118), 'scale': 34, 'size': 0.40, 'amount': 0.09, 'opacity': 0.7}]
club_recipes = {
    'ecorce_massue': {'kind': 'wood', 'low': (44, 30, 20), 'high': (122, 90, 56), 'axis': 2},
    'bois_clair': {'kind': 'wood', 'low': (170, 128, 76), 'high': (222, 188, 128), 'axis': 2},
    'racine': {'kind': 'wood', 'low': (58, 40, 24), 'high': (142, 110, 70), 'axis': 2},
    'roche': {'kind': 'stone', 'low': (70, 72, 68), 'high': (122, 120, 108), 'cells': 7},
    'mousse': recipes['mousse'], 'lichen': recipes['lichen'], 'lueur_ambre_doux': recipes['lueur_ambre_doux'],
    'corde': recipes['corde'], 'cuir_brun': recipes['cuir_brun'],
    'lueur_champi': recipes['lueur_champi'], 'pied_champi': recipes['pied_champi'], 'pois_champi': recipes['pois_champi'], 'lueur_ambre': recipes['lueur_ambre'],
    'cuir_brin': {'kind': 'leather', 'low': (70, 44, 26), 'high': (130, 90, 56)},
    'metal_fer': {'kind': 'metal', 'low': (58, 58, 62), 'high': (112, 114, 118), 'rust': ((136, 72, 36), 0.45)},
}
sc.finish({'massue_troll': club_objs}, 'armes', club_recipes, club_marks, small=small_m, size=1024, ao_distance=0.12)
