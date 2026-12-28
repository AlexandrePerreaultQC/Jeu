"""Troll 3 de sonnet, « Le Veilleur des Galeries » : un troll des cavernes à la peau de cendre,
grandes oreilles de chauve-souris, mufle retroussé, plaques d'ardoise qui sortent de la chair,
grappes d'améthystes et veines qui luisent, cierges fondus sur l'épaule, collier de vieilles pièces,
roue de wagonnet en boucle de ceinture, pic de mineur planté dans le dos et une massue à géode.

python sonnet_3.py <copie du jeu> <dossier de sortie> [--brouillon]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sonnet_commun as sc
from sonnet_commun import V, UP, SIDES, forme, kit, painter, np, mirror

forme.clear()
rnd = random.Random(52)
batch, tiny = sc.Batch(), sc.Batch()

EYE_Y, EYE_Z, EYE_X = 1.628, -0.320, 0.080


def eye_at(s):
    return V((s * EYE_X, EYE_Y, EYE_Z))


def frame_at(n):
    """Deux tangentes (haut, côté) d'une normale."""
    u = UP - n * UP.dot(n)
    u = u.normalized() if u.length > 1e-4 else n.orthogonal().normalized()
    return u, n.cross(u)


# =============================================================================
# Torse et tête
# =============================================================================
torso = sc.balls([
    ((0.0, 0.750, 0.02), (0.285, 0.150, 0.250)),
    ((0.0, 0.885, -0.03), (0.320, 0.180, 0.265)),
    ((0.0, 1.040, -0.04), (0.345, 0.210, 0.285)),
    ((0.0, 1.210, -0.02), (0.425, 0.220, 0.310)),
    ((0.0, 1.345, 0.08), (0.455, 0.215, 0.300)),
    ((0.0, 1.440, 0.15), (0.330, 0.195, 0.235)),     # la bosse
    ((0.0, 1.500, -0.04), (0.185, 0.145, 0.175)),
])
for s in SIDES:
    torso += sc.balls([
        ((s * 0.178, 1.265, -0.205), (0.178, 0.118, 0.092), (0, 0, s * 0.16)),
        ((s * 0.405, 1.385, 0.025), (0.195, 0.172, 0.205)),
        ((s * 0.232, 1.505, 0.035), (0.165, 0.108, 0.170), (0, 0, -s * 0.36)),
        ((s * 0.315, 1.140, 0.075), (0.135, 0.210, 0.155)),
        ((s * 0.150, 0.755, 0.115), (0.165, 0.128, 0.150)),
    ])

head = sc.balls([
    ((0.0, 1.668, -0.100), (0.170, 0.136, 0.170)),
    ((0.0, 1.600, -0.030), (0.172, 0.150, 0.158)),
    ((0.0, 1.678, -0.215), (0.140, 0.060, 0.090)),
    ((0.0, 1.524, -0.290), (0.100, 0.074, 0.084)),   # mufle
    ((0.0, 1.418, -0.232), (0.172, 0.078, 0.142)),   # mâchoire en avant
    ((0.0, 1.394, -0.322), (0.102, 0.052, 0.066)),   # menton
])
for s in SIDES:
    head += sc.balls([
        ((s * 0.130, 1.578, -0.232), (0.072, 0.052, 0.072)),   # pommette saillante
        ((s * 0.122, 1.468, -0.200), (0.086, 0.078, 0.082)),
        ((s * 0.090, 1.642, -0.262), (0.062, 0.050, 0.070)),   # pourtour de l'œil
    ])
    head.append(sc.curve_tube('derme', [mirror((0.014, 1.650, -0.342), s), mirror((0.062, 1.676, -0.354), s),
                                         mirror((0.118, 1.700, -0.320), s), mirror((0.166, 1.668, -0.248), s)],
                              [0.021, 0.030, 0.026, 0.015], 12, 1.0, 24))
nose = [sc.curve_tube('derme', [(0.0, 1.668, -0.325), (0.0, 1.618, -0.356), (0.0, 1.575, -0.388)], [0.020, 0.029, 0.033], 12, 1.0, 16)]
nose += sc.balls([((0.0, 1.564, -0.374), (0.056, 0.040, 0.042))])
for s in SIDES:
    nose += sc.balls([((s * 0.042, 1.554, -0.358), (0.032, 0.028, 0.032))])
lip_up = [(-0.132, 1.468, -0.268), (-0.072, 1.490, -0.345), (0.0, 1.496, -0.362), (0.072, 1.490, -0.345), (0.132, 1.468, -0.268)]
lip_low = [(-0.142, 1.466, -0.265), (-0.082, 1.428, -0.355), (0.0, 1.420, -0.372), (0.082, 1.428, -0.355), (0.142, 1.466, -0.265)]
lips = [sc.curve_tube('derme', lip_up, [0.011, 0.016, 0.017, 0.016, 0.011], 10, 1.0, 30),
        sc.curve_tube('derme', lip_low, [0.015, 0.024, 0.026, 0.024, 0.015], 10, 1.0, 30)]

sockets = sc.cutter([forme.ball((s * EYE_X, EYE_Y, -0.362), (0.038, 0.028, 0.046)) for s in SIDES])
nostrils = sc.cutter([forme.ball((s * 0.027, 1.556, -0.412), (0.012, 0.016, 0.022), (0, 0, s * 0.45)) for s in SIDES])
mouth_parts = []
for i in range(9):
    x = -0.100 + 0.025 * i
    mouth_parts.append(forme.ball((x, 1.458 - 1.0 * x * x, -0.335 + 4.2 * x * x), (0.028, 0.019, 0.064)))
mouth = sc.cutter(mouth_parts)

for s in SIDES:   # le bourrelet de lèvre d'où sort chaque croc
    lips += sc.balls([((s * 0.092, 1.432, -0.366), (0.032, 0.022, 0.030))])
body = sc.skin('derme_corps', torso + head + nose + lips, 0.0062, [sockets, nostrils, mouth], smooth=3)
lids = []
for s in SIDES:
    lids += sc.lid_tubes('derme', eye_at(s), s, 0.0262, 0.48, 0.54, 0.0165, 0.0100, 0.010)
body = sc.skin('derme_corps', [body] + lids, 0.0058, smooth=1)
forme.paint(body, kit.material('derme'))

# --- sculpture ----------------------------------------------------------------
LINES = []
for s in SIDES:
    LINES += [
        ('pec', [mirror((0.02, 1.155, -0.37), s), mirror((0.17, 1.14, -0.34), s), mirror((0.29, 1.19, -0.26), s)], 0.024, 0.016),
        ('cote', [mirror((0.30, 1.10, -0.20), s), mirror((0.38, 1.07, -0.10), s), mirror((0.43, 1.07, 0.05), s)], 0.015, 0.013),
        ('cote', [mirror((0.29, 1.03, -0.21), s), mirror((0.37, 0.99, -0.11), s), mirror((0.40, 0.98, 0.02), s)], 0.015, 0.012),
        ('cote', [mirror((0.27, 0.965, -0.22), s), mirror((0.35, 0.91, -0.12), s), mirror((0.37, 0.90, -0.02), s)], 0.015, 0.011),
        ('nez', [mirror((0.045, 1.560, -0.388), s), mirror((0.098, 1.528, -0.355), s), mirror((0.128, 1.480, -0.310), s), mirror((0.132, 1.440, -0.285), s)], 0.010, 0.009),
        ('cerne', [mirror((0.040, 1.608, -0.337), s), mirror((0.080, 1.596, -0.343), s), mirror((0.122, 1.612, -0.310), s)], 0.008, 0.006),
        ('patte', [mirror((0.118, 1.640, -0.310), s), mirror((0.150, 1.646, -0.270), s)], 0.006, 0.005),
        ('cou', [mirror((0.06, 1.40, -0.22), s), mirror((0.14, 1.43, -0.15), s), mirror((0.20, 1.49, -0.08), s)], 0.013, 0.009),
    ]
LINES += [
    ('sternum', [(0.0, 1.35, -0.30), (0.0, 1.25, -0.34), (0.0, 1.15, -0.36)], 0.022, 0.013),
    ('ligne', [(0.0, 1.12, -0.36), (0.0, 1.0, -0.37), (0.0, 0.90, -0.33)], 0.014, 0.010),
    ('abdo', [(-0.20, 1.07, -0.32), (-0.08, 1.05, -0.37), (0.0, 1.055, -0.37), (0.08, 1.05, -0.37), (0.20, 1.07, -0.32)], 0.014, 0.009),
    ('abdo', [(-0.19, 0.975, -0.31), (-0.08, 0.955, -0.36), (0.0, 0.960, -0.36), (0.08, 0.955, -0.36), (0.19, 0.975, -0.31)], 0.014, 0.009),
    ('abdo', [(-0.17, 0.885, -0.28), (-0.07, 0.870, -0.32), (0.0, 0.875, -0.32), (0.07, 0.870, -0.32), (0.17, 0.885, -0.28)], 0.014, 0.009),
    ('dos', [(0.0, 1.40, 0.38), (0.0, 1.20, 0.34), (0.0, 0.98, 0.26), (0.0, 0.86, 0.24)], 0.022, 0.016),
    ('front', [(-0.10, 1.725, -0.27), (-0.03, 1.735, -0.30), (0.04, 1.730, -0.30), (0.10, 1.722, -0.27)], 0.008, 0.006),
    ('front', [(-0.07, 1.750, -0.25), (0.0, 1.760, -0.27), (0.07, 1.750, -0.25)], 0.007, 0.005),
    ('arete', [(-0.016, 1.652, -0.360), (0.0, 1.645, -0.368), (0.016, 1.652, -0.360)], 0.006, 0.004),
    ('menton', [(0.0, 1.410, -0.38), (0.0, 1.385, -0.385), (0.0, 1.360, -0.36)], 0.010, 0.009),
]
surf = kit.Surface(body)
snapped = []
for tag, pts, width, depth in LINES:
    line = surf.line(pts, 22)
    kit.groove(body, line, width, depth, depth * 0.40)
    snapped.append((tag, line))
WARTS = [((0.040, 1.535, -0.388), 0.009), ((-0.135, 1.545, -0.29), 0.013), ((0.110, 1.45, -0.34), 0.010), ((-0.07, 1.750, -0.23), 0.012),
         ((0.34, 1.24, -0.22), 0.019), ((-0.28, 1.02, -0.29), 0.017), ((0.20, 0.90, -0.33), 0.012)]
placed_warts = sc.warts(body, WARTS)

# emplacements : plaques de pierre, grappes de cristal, veines. La peau les entoure d'un bourrelet.
PLATES = [  # (point visé, demi-largeur, demi-hauteur, épaisseur, graine)
    ((0.0, 1.600, 0.30), 0.085, 0.075, 0.045, 1), ((0.0, 1.455, 0.40), 0.095, 0.085, 0.052, 2), ((0.0, 1.300, 0.40), 0.085, 0.080, 0.048, 3),
    ((0.0, 1.150, 0.36), 0.070, 0.066, 0.038, 4), ((0.0, 1.030, 0.31), 0.052, 0.050, 0.030, 5),
    ((0.200, 1.540, 0.215), 0.085, 0.070, 0.040, 6), ((-0.215, 1.530, 0.225), 0.072, 0.064, 0.036, 7),
    ((0.270, 1.330, 0.330), 0.085, 0.095, 0.040, 8), ((-0.265, 1.200, 0.300), 0.078, 0.088, 0.036, 9),
    ((0.300, 1.040, 0.230), 0.060, 0.064, 0.030, 10),
    ((0.075, 1.712, -0.330), 0.048, 0.028, 0.026, 11), ((-0.078, 1.710, -0.330), 0.050, 0.030, 0.028, 12),
    ((0.0, 1.758, -0.250), 0.038, 0.034, 0.024, 13), ((-0.090, 1.790, -0.110), 0.055, 0.048, 0.030, 14),
    ((0.060, 1.805, -0.030), 0.060, 0.050, 0.034, 15), ((-0.020, 1.760, 0.070), 0.055, 0.050, 0.032, 16),
    ((0.150, 1.625, 0.130), 0.050, 0.045, 0.028, 17), ((-0.150, 1.650, 0.075), 0.052, 0.046, 0.030, 18),
    ((0.215, 1.150, -0.300), 0.052, 0.040, 0.022, 19), ((-0.350, 1.080, -0.020), 0.045, 0.060, 0.024, 20),
]
CLUSTERS = [  # (point, direction, longueur, nombre, évasement, graine)
    ((-0.140, 1.505, 0.290), (-0.34, 0.86, 0.40), 0.330, 9, 0.70, 3),
    ((0.185, 1.455, 0.320), (0.42, 0.66, 0.62), 0.250, 8, 0.75, 4),
    ((0.030, 1.225, 0.380), (0.05, 0.30, 0.95), 0.150, 6, 0.80, 5),
    ((0.285, 1.170, 0.250), (0.75, 0.10, 0.60), 0.110, 5, 0.70, 6),
    ((0.052, 1.748, -0.255), (0.36, 1.0, -0.42), 0.155, 4, 0.45, 7),
    ((-0.300, 1.000, 0.150), (-0.70, 0.10, 0.55), 0.090, 4, 0.60, 8),
]
surf = kit.Surface(body)
plate_at = []
collar = []
for at, a, b, thick, seed in PLATES:
    p, n = surf.near(at)
    u, w = frame_at(n)
    plate_at.append((at, a, b, thick, seed))
    for k in range(10):
        ang = math.tau * k / 10
        q, _ = surf.near(p + w * math.cos(ang) * a * 1.04 + u * math.sin(ang) * b * 1.04)
        collar.append((q, max(0.016, min(a, b) * 0.50), min(a, b) * 0.16))
kit.bumps(body, collar)
surf = kit.Surface(body)
cluster_at = []
for at, direction, length, count, spread, seed in CLUSTERS:
    p, n = surf.near(at)
    cluster_at.append((p, V(direction).normalized(), length, count, spread, seed))
kit.bumps(body, [(p, length * 0.42, length * 0.10) for p, d, length, count, spread, seed in cluster_at])

# veines lumineuses : des fissures qui partent des grappes et courent sur la peau
VEINS = [
    [(-0.140, 1.505, 0.295), (-0.180, 1.420, 0.340), (-0.130, 1.330, 0.390), (-0.160, 1.230, 0.380), (-0.110, 1.150, 0.355)],
    [(-0.150, 1.505, 0.280), (-0.280, 1.500, 0.190), (-0.300, 1.420, 0.230)],
    [(-0.130, 1.520, 0.290), (-0.070, 1.570, 0.250), (-0.060, 1.640, 0.160)],
    [(0.185, 1.455, 0.320), (0.150, 1.360, 0.385), (0.185, 1.270, 0.375), (0.140, 1.180, 0.360)],
    [(0.200, 1.455, 0.310), (0.310, 1.420, 0.215), (0.350, 1.330, 0.180)],
    [(0.030, 1.225, 0.385), (-0.040, 1.130, 0.350), (-0.015, 1.050, 0.320)],
    [(-0.235, 1.195, -0.300), (-0.300, 1.120, -0.265), (-0.245, 1.050, -0.285), (-0.305, 0.975, -0.245)],
    [(0.285, 1.170, 0.250), (0.350, 1.100, 0.140), (0.370, 1.040, 0.060)],
]
def jagged(pts, seed, amount=0.016):
    """Une ligne brisée : un point en plus au milieu de chaque tronçon, jeté de côté."""
    r = random.Random(seed)
    out = [V(pts[0])]
    for a, b in zip(pts, pts[1:]):
        a, b = V(a), V(b)
        mid = a.lerp(b, 0.5) + V((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * amount
        out += [mid, b]
    return out


def polyline(surface, pts, per=4):
    """Points collés à la peau le long d'une ligne brisée (angles francs, sans lissage)."""
    out = []
    for a, b in zip(pts, pts[1:]):
        for i in range(per):
            out.append(surface.near(V(a).lerp(V(b), i / per))[0])
    out.append(surface.near(pts[-1])[0])
    return out


surf = kit.Surface(body)
VEINS = [jagged(pts, 100 + k) for k, pts in enumerate(VEINS)]
vein_lines = [polyline(surf, pts) for pts in VEINS]
for line in vein_lines:
    kit.groove(body, line, 0.012, 0.0110, 0.0045)
kit.noise_skin(body, 13, 0.0032, 81)
kit.noise_skin(body, 46, 0.0012, 82)

FACE = lambda p: (p[:, 1] > 1.34) & (p[:, 2] < -0.09) & (np.abs(p[:, 0]) < 0.22)
sc.decimate_region(body, FACE, 9000)
sc.decimate_region(body, lambda p: ~FACE(p), 5000)
body_surf = kit.Surface(body)


# =============================================================================
# Plaques de pierre, cristaux, veines
# =============================================================================
def stone_plate(b, surface, at, a, c, thick, seed, mat='ardoise', sides=8, sink=0.014):
    """Un éclat de pierre qui sort de la chair : base enfoncée sous la peau, dessus à facettes."""
    r = random.Random(seed)
    p, n = surface.near(at)
    u, w = frame_at(n)
    start = r.uniform(0, math.tau)
    rings, grads = [], []
    jit = [r.uniform(0.78, 1.20) for _ in range(sides)]
    top_h = [r.uniform(0.72, 1.12) for _ in range(sides)]
    for level, (scale, height, g) in enumerate(((1.00, -sink, 0.0), (1.02, thick * 0.55, 0.45), (0.62, thick * 1.0, 0.85))):
        ring = []
        for k in range(sides):
            ang = start + math.tau * k / sides
            q, nq = surface.near(p + w * math.cos(ang) * a * scale * jit[k] + u * math.sin(ang) * c * scale * jit[k])
            h = height if level == 0 else height * (top_h[k] if level == 2 else 1.0)
            ring.append(q + nq * h)
        rings.append(ring)
        grads += [g] * sides
    crest = p + n * thick * 1.30 + w * r.uniform(-0.25, 0.25) * a + u * r.uniform(-0.25, 0.25) * c
    verts = [v for ring in rings for v in ring] + [crest]
    grads.append(1.0)
    faces = []
    for level in range(2):
        for k in range(sides):
            a0, b0 = level * sides + k, level * sides + (k + 1) % sides
            faces.append((a0, b0, b0 + sides, a0 + sides))
    for k in range(sides):
        faces.append((2 * sides + k, 2 * sides + (k + 1) % sides, 3 * sides))
    b.add(mat, verts, faces, grads)


for at, a, c, thick, seed in plate_at:
    stone_plate(batch, body_surf, at, a, c, thick, seed)
    if a > 0.06:  # de petits éclats autour des grandes plaques
        p, n = body_surf.near(at)
        u, w = frame_at(n)
        for k in range(3):
            ang = math.tau * (k + 0.3 * seed) / 3
            stone_plate(batch, body_surf, p + w * math.cos(ang) * a * 1.28 + u * math.sin(ang) * c * 1.28, a * 0.24, c * 0.22, thick * 0.55, seed * 10 + k, sides=5, sink=0.008)


def gem(b, mat, base, direction, length, radius, sides=6, turn=0.0):
    """Cristal effilé : fût à facettes, pointe taillée (un peu moins régulier que kit.crystal)."""
    bb, d = V(base), V(direction).normalized()
    u = d.orthogonal().normalized()
    w = d.cross(u)
    verts, grads = [], []
    for level, (rr, h, g) in enumerate(((0.74, -radius * 0.6, 0.0), (1.0, length * 0.30, 0.35), (0.86, length * 0.70, 0.72))):
        for k in range(sides):
            a = math.tau * k / sides + turn
            off = (u * math.cos(a) + w * math.sin(a)) * radius * rr * (1.0 if k % 2 == 0 else 0.80)
            verts.append(bb + d * h + off)
            grads.append(g)
    verts.append(bb + d * length)
    grads.append(1.0)
    faces = []
    for level in range(2):
        for k in range(sides):
            a0, b0 = level * sides + k, level * sides + (k + 1) % sides
            faces.append((a0, b0, b0 + sides, a0 + sides))
    faces += [(2 * sides + k, 2 * sides + (k + 1) % sides, 3 * sides) for k in range(sides)]
    b.add(mat, verts, faces, grads)


def geode_cluster(b, b_glow, base, direction, length, count, spread, seed, mat='cristal', glow='lueur_amethyste'):
    """Une grappe : un grand prisme, d'autres penchés autour, et de petits éclats qui luisent au pied."""
    r = random.Random(seed)
    n = V(direction).normalized()
    u = n.orthogonal().normalized()
    w = n.cross(u)
    base = V(base)
    for i in range(count):
        a = math.tau * i / max(count - 1, 1) + r.uniform(-0.4, 0.4)
        k = 0.0 if i == 0 else r.uniform(0.35, 1.0)
        off = (u * math.cos(a) + w * math.sin(a)) * k * length * 0.28
        lean = (n + off.normalized() * spread * k * r.uniform(0.55, 1.1)).normalized() if i else n
        ln = length if i == 0 else length * r.uniform(0.35, 0.72)
        rad = ln * r.uniform(0.105, 0.15)
        gem(b, mat, base + off - n * length * 0.06, lean, ln, rad, 6, r.uniform(0, 1))
    for i in range(count):
        a = math.tau * i / count + r.uniform(-0.3, 0.3)
        off = (u * math.cos(a) + w * math.sin(a)) * length * r.uniform(0.20, 0.36)
        gem(b_glow, glow, base + off - n * length * 0.03, (n + off.normalized() * 0.9).normalized(), length * r.uniform(0.11, 0.22), length * 0.028, 5, r.uniform(0, 1))


for p, d, length, count, spread, seed in cluster_at:
    q, nq = body_surf.near(p)
    geode_cluster(batch, tiny, q, d, length, count, spread, seed)


def glow_vein(b, surface, pts, radius, off=-0.0030):
    snapped_pts = []
    for q in polyline(surface, pts, 2):
        c, n = surface.near(q)
        snapped_pts.append(c + n * off)
    last = len(snapped_pts) - 1
    radii = [radius * max(0.28, 1.0 - 0.72 * (i / last) ** 1.3) for i in range(last + 1)]
    kit.tube(b, 'lueur_veine', snapped_pts, radii, 3, 0.7, 0.0, 1.0)


for k, pts in enumerate(VEINS):
    glow_vein(tiny, body_surf, pts, 0.0052 if pts[0][2] > 0 else 0.0038)
    branch = random.Random(200 + k)
    p0 = V(pts[len(pts) // 2])
    glow_vein(tiny, body_surf, [p0, p0 + V((branch.uniform(-0.07, 0.07), -0.05, branch.uniform(-0.04, 0.04))),
                                p0 + V((branch.uniform(-0.11, 0.11), -0.09, branch.uniform(-0.05, 0.05)))], 0.0030)

# =============================================================================
# Visage : yeux, crocs, dents, anneau, narines
# =============================================================================
for s in SIDES:
    sc.eyeball(tiny, eye_at(s) + V((0, -0.0005, -0.001)), 0.0268, s, iris='lueur_violet', iris_size=0.84, slit=0.36)
kit.ball(tiny, 'langue', (0.0, 1.438, -0.305), (0.060, 0.012, 0.055), 10, 6)

fang_batch = sc.Batch()
for s in SIDES:
    path = [(s * 0.084, 1.438, -0.360), (s * 0.104, 1.484, -0.400), (s * 0.116, 1.534, -0.394), (s * 0.114, 1.574 if s > 0 else 1.546, -0.372)]
    kit.horn(fang_batch, 'croc', path, 0.021, 0.004 if s > 0 else 0.010, 8, 14, 0.0, 0.0, 1.0)
fangs = fang_batch.objects('croc')
for i, (x, h, rad, mat) in enumerate(((-0.052, 0.028, 0.0130, 'croc'), (-0.026, 0.017, 0.0115, 'croc'), (0.002, 0.034, 0.0140, 'croc'),
                                       (0.030, 0.028, 0.0135, 'metal_or'), (0.056, 0.030, 0.0130, 'croc'))):
    b0 = V((x, 1.436 - 0.6 * x * x, -0.362 + 3.8 * x * x))
    kit.spike(tiny, mat, b0 - V((0, 0.008, 0)), b0 + V((x * 0.08, h, -0.002)), rad, 5, 0.25, 1.0)
for x, h, rad in ((-0.058, 0.034, 0.0118), (-0.022, 0.020, 0.0110), (0.018, 0.022, 0.0110), (0.058, 0.036, 0.0122)):
    t0 = V((x, 1.492 - 0.6 * x * x, -0.358 + 3.8 * x * x))
    kit.spike(tiny, 'croc', t0 + V((0, 0.008, 0)), t0 + V((x * 0.05, -h, -0.003)), rad, 5, 0.2, 1.0)
gem(tiny, 'cristal', (-0.030, 1.486, -0.352), (-0.05, -1.0, -0.25), 0.038, 0.011, 5, 0.3)

# oreilles de chauve-souris, hautes et pointues
ears = []
for s in SIDES:
    notches = [(0.55, 0.40)] if s > 0 else [(0.35, 0.30), (0.68, 0.45)]
    e = sc.ear('derme', (s * 0.140, 1.650, -0.070), (s * 0.405, 1.945, -0.005), 0.105, (s * -0.22, -0.12, -1.0),
               0.10, 0.052, 0.015, notches, 'oreille%s' % ('D' if s > 0 else 'G'), 620, 0.012, 20, 14)
    ears.append(e)
ear_surf_d = kit.Surface(ears[0])
kit.torus(tiny, 'metal_or', (0.345, 1.828, -0.040), (0.45, -0.25, -1.0), 0.032, 0.0068, 14, 6)
kit.torus(tiny, 'metal_or', (0.374, 1.882, -0.026), (0.45, -0.25, -1.0), 0.020, 0.0055, 12, 5)
kit.torus(tiny, 'metal_or', (-0.270, 1.758, -0.052), (-0.45, -0.25, -1.0), 0.024, 0.0060, 12, 5)

# =============================================================================
# Cierges fondus sur l'épaule
# =============================================================================
def candle(at, height, radius, seed):
    r = random.Random(seed)
    p, n = body_surf.near(at)
    base = p - n * 0.012
    up = (UP * 3.0 + n).normalized()
    top = base + up * height
    kit.lathe(batch, 'cire', base, up, [(radius * 1.18, 0.0, 0.0), (radius * 1.02, height * 0.18, 0.3), (radius, height * 0.96, 0.8), (radius * 1.06, height, 0.95), (radius * 0.55, height * 0.96, 1.0)], 9)
    for k in range(4):
        a = math.tau * k / 4 + r.uniform(-0.5, 0.5)
        u = up.orthogonal().normalized()
        side = u * math.cos(a) + up.cross(u) * math.sin(a)
        run = r.uniform(0.25, 0.75) * height
        kit.tube(tiny, 'cire', [top + side * radius * 0.96, top + side * radius * 1.06 - up * run * 0.5, top + side * radius * 1.02 - up * run], [radius * 0.22, radius * 0.20, radius * 0.28], 4, 1.0, 1.0, 0.6)
    kit.spike(tiny, 'meche', top - up * 0.004, top + up * 0.018, 0.0038, 4, 0.0, 1.0)
    flame = top + up * 0.022
    kit.lathe(tiny, 'lueur_flamme', flame, up, [(0.005, 0.0, 0.0), (radius * 0.68, 0.020, 0.35), (radius * 0.44, 0.046, 0.7), (0.0, 0.082, 1.0)], 7)


for at, height, radius, seed in (((-0.305, 1.590, -0.030), 0.165, 0.032, 61), ((-0.252, 1.620, 0.050), 0.105, 0.025, 62),
                                 ((-0.345, 1.555, -0.095), 0.085, 0.023, 63), ((-0.232, 1.625, -0.055), 0.060, 0.019, 64),
                                 ((-0.355, 1.540, 0.080), 0.120, 0.026, 65)):
    candle(at, height, radius, seed)
# la cire a coulé sur la peau : des langues pâles sous les cierges
WAX_RUNS = [[(-0.305, 1.585, -0.060), (-0.318, 1.520, -0.135), (-0.320, 1.455, -0.165)],
            [(-0.262, 1.605, 0.130), (-0.270, 1.520, 0.230), (-0.262, 1.440, 0.290)],
            [(-0.340, 1.560, -0.060), (-0.372, 1.500, -0.085)]]

# =============================================================================
# Collier de vieilles pièces et d'un éclat d'améthyste
# =============================================================================
necklace = [(-0.265, 1.520, -0.135), (-0.205, 1.390, -0.305), (-0.105, 1.275, -0.385), (0.0, 1.240, -0.410), (0.105, 1.275, -0.385), (0.205, 1.390, -0.305), (0.265, 1.520, -0.135)]
line = [body_surf.near(q)[0] + body_surf.near(q)[1] * 0.012 for q in kit.curve(necklace, 34)]
kit.tube(batch, 'cuir_grotte', line, 0.0088, 4, 1.0, 0.0, 1.0)


def coin(centre, normal, r, seed):
    n = V(normal).normalized()
    u, w = frame_at(n)
    jit = random.Random(seed)
    tilt = u * jit.uniform(-0.18, 0.18) + w * jit.uniform(-0.18, 0.18)
    n = (n + tilt).normalized()
    c = V(centre)
    kit.lathe(batch, 'metal_or', c - n * 0.0035, n, [(0.0, 0.0, 0.3), (r * 0.94, 0.0, 0.2), (r, 0.0035, 0.5), (r * 0.94, 0.0075, 0.9), (r * 0.62, 0.0060, 0.7), (r * 0.52, 0.0085, 1.0), (0.0, 0.0085, 0.8)], 9)
    kit.torus(tiny, 'metal_or', c + u * (r + 0.006), n.cross(u), 0.0075, 0.0024, 8, 3)


coin_faces = []
path_len = [0.0]
for a, b in zip(line, line[1:]):
    path_len.append(path_len[-1] + (b - a).length)
total = path_len[-1]
step = 0.064
k = 0
d = 0.035
while d < total - 0.035:
    i = max(1, next(j for j, v in enumerate(path_len) if v >= d))
    t = (d - path_len[i - 1]) / max(path_len[i] - path_len[i - 1], 1e-6)
    at = line[i - 1].lerp(line[i], t)
    if abs(at.x) > 0.050:
        p, n = body_surf.near(at - UP * 0.038)
        radius = rnd.uniform(0.023, 0.030)
        coin(p + n * 0.012, n, radius, 300 + k)
        coin_faces.append((p + n * 0.022, radius))
    d += step
    k += 1
# le grand éclat au centre, serti d'or
p, n = body_surf.near((0.0, 1.170, -0.45))
geode_at = p + n * 0.030
gem(batch, 'cristal', geode_at + UP * 0.052, (0.0, -1.0, -0.14), 0.150, 0.034, 6, 0.5)
gem(tiny, 'lueur_amethyste', geode_at + UP * 0.030, (0.0, -1.0, -0.22), 0.088, 0.017, 5, 0.9)
kit.lathe(batch, 'metal_or', geode_at + UP * 0.040, (0, 1, 0), [(0.038, 0.0, 0.2), (0.042, 0.014, 0.6), (0.026, 0.030, 0.9), (0.006, 0.040, 1.0)], 10)
for k in range(4):
    a = math.tau * k / 4 + 0.4
    side = V((math.cos(a), 0, math.sin(a)))
    kit.spike(tiny, 'metal_or', geode_at + UP * 0.044 + side * 0.032, geode_at - UP * 0.015 + side * 0.026, 0.0062, 4, 0.2, 1.0)
kit.tube(tiny, 'cuir_grotte', [body_surf.near((0.0, 1.235, -0.45))[0] + body_surf.near((0.0, 1.235, -0.45))[1] * 0.012, geode_at + UP * 0.075], 0.0075, 4)

# =============================================================================
# Ceinture, roue de wagonnet, pagne de cuir
# =============================================================================
BELT_Y = 0.815


def around(y, a, off):
    p = body_surf.around(y, a)
    n = V((math.sin(a), 0, -math.cos(a)))
    return V((p.x, y, p.z)) + n * off


belt_pts = [around(BELT_Y - 0.035 * math.cos(math.tau * i / 24) * 0.6, math.tau * i / 24, 0.012) for i in range(25)]
belt = kit.ribbon(batch, 'cuir_grotte', body_surf, belt_pts, 0.098, 0.020, 0.004, 40)
kit.studs(tiny, 'metal_fer', belt, 0.115, 0.0125)

front_flap, front_grid = sc.flap(body_surf, tiny, 'cuir_sombre', 'pan_avant', -0.56, 0.52, BELT_Y - 0.035, 0.445, 0.028, 0.14, 13, 6, 8, 0.052, 0.015, 'corde')
back_flap, back_grid = sc.flap(body_surf, tiny, 'cuir_sombre', 'pan_arriere', math.pi - 0.70, math.pi + 0.68, BELT_Y - 0.030, 0.47, 0.028, 0.14, 29, 6, 8, 0.058, 0.015, 'corde')
patch = sc.patch_on(tiny, 'cuir_grotte', 'piece_pagne', front_grid, (2, 3, 4), (4, 5, 6), (0, 0, -1))
for i, (a, ln, mat) in enumerate(((-0.78, 0.17, 'cuir_grotte'), (-0.66, 0.24, 'cuir_sombre'), (0.66, 0.22, 'cuir_grotte'), (0.80, 0.15, 'cuir_sombre'),
                                    (2.05, 0.20, 'cuir_grotte'), (-2.05, 0.22, 'cuir_grotte'), (2.25, 0.14, 'cuir_sombre'), (-2.28, 0.15, 'cuir_sombre'))):
    top = around(BELT_Y - 0.05, a, 0.030)
    low = around(BELT_Y - 0.05 - ln, a, 0.052)
    kit.tube(batch, mat, kit.curve([top, top.lerp(low, 0.5) + V((math.sin(a), 0, -math.cos(a))) * 0.020, low], 7), [0.024, 0.022, 0.018, 0.010], 4, 0.30, 0.0, 1.0)
    gem(tiny, 'croc', low + V((0, 0.012, 0)), (0, -1.0, 0), 0.045, 0.011, 5, i)

# boucle : une petite roue de wagonnet
wheel_c = around(BELT_Y - 0.020, -0.06, 0.055)
wheel_n = V((math.sin(-0.06), 0, -math.cos(-0.06)))
u, w = frame_at(wheel_n)
kit.torus(batch, 'metal_fer', wheel_c, wheel_n, 0.100, 0.018, 18, 6)
kit.torus(batch, 'metal_fer', wheel_c + wheel_n * 0.006, wheel_n, 0.082, 0.0085, 18, 5)
kit.lathe(batch, 'metal_fer', wheel_c - wheel_n * 0.012, wheel_n, [(0.036, 0.0, 0.2), (0.033, 0.030, 0.6), (0.018, 0.038, 0.9), (0.0, 0.040, 1.0)], 10)
for k in range(6):
    a = math.tau * k / 6 + 0.25
    d = u * math.cos(a) + w * math.sin(a)
    kit.tube(batch, 'metal_fer', [wheel_c + d * 0.028, wheel_c + d * 0.090], [0.0115, 0.0095], 5, 1.0, 0.0, 1.0)
    kit.rivet(tiny, 'metal_fer', wheel_c + d * 0.100 + wheel_n * 0.016, wheel_n, 0.0085)

# =============================================================================
# Pic de mineur planté dans le dos
# =============================================================================
pick_in = body_surf.near((0.170, 1.240, 0.400))[0]
pick_dir = V((0.38, 0.42, 0.82)).normalized()
haft_end = pick_in + pick_dir * 0.50
kit.tube(batch, 'bois_mine', [pick_in + pick_dir * 0.030, pick_in + pick_dir * 0.26, haft_end], [0.024, 0.026, 0.033], 6, 1.0, 0.0, 1.0)
kit.torus(tiny, 'metal_fer', haft_end - pick_dir * 0.020, pick_dir, 0.032, 0.0085, 10, 4)
head_axis = pick_dir.cross(UP).normalized()
crown = pick_in + pick_dir * 0.085
iron = [crown - head_axis * 0.24 - pick_dir * 0.095, crown - head_axis * 0.12 + pick_dir * 0.004, crown, crown + head_axis * 0.13 + pick_dir * 0.012, crown + head_axis * 0.26 - pick_dir * 0.060]
kit.tube(batch, 'fer_rouille', kit.curve(iron, 14), [0.004, 0.028, 0.040, 0.028, 0.004], 6, 0.70, 0.0, 1.0)
kit.torus(batch, 'metal_fer', crown, pick_dir, 0.034, 0.012, 10, 4)
kit.torus(batch, 'derme', pick_in + pick_dir * 0.004, pick_dir, 0.038, 0.017, 12, 6)

body_objs = [body, front_flap, back_flap, patch] + ears + fangs + batch.objects('c')
small_c = tiny.objects('petit_c')
body_objs += small_c

# =============================================================================
# Bras : poings de cristal, plaques, veines qui luisent, bracelets de cuir
# =============================================================================
arm_vol = sc.balls([
    ((0.0, 0.006, 0.0), (0.172, 0.162, 0.174)),
    ((0.0, -0.075, -0.006), (0.146, 0.136, 0.152)),
    ((0.0, -0.180, -0.014), (0.116, 0.140, 0.122)),
    ((0.0, -0.290, 0.012), (0.104, 0.116, 0.108)),
    ((0.0, -0.345, 0.012), (0.098, 0.096, 0.102)),
    ((0.0, -0.430, -0.004), (0.140, 0.128, 0.142)),
    ((0.0, -0.502, -0.006), (0.128, 0.120, 0.130)),
])
arm_vol += sc.chain([(0.0, -0.50, -0.004, 0.118, 0.102, 0.116), (0.0, -0.59, 0.014, 0.096, 0.074, 0.098)], 5)
hand_vol, nails, knuckles = sc.fist(0.037, 0.074)
arm = sc.skin('derme_bras', arm_vol + hand_vol, 0.0062, smooth=3)
forme.paint(arm, kit.material('derme_bras'))
ARM_LINES = []
for side in (-1, 1):
    ARM_LINES.append(([V((side * 0.14, -0.10, -0.02)), V((side * 0.13, -0.20, 0.0)), V((side * 0.11, -0.29, 0.02))], 0.022, 0.011))
    ARM_LINES.append(([V((side * 0.11, -0.37, -0.08)), V((side * 0.09, -0.46, -0.11)), V((side * 0.05, -0.54, -0.10))], 0.020, 0.009))
    ARM_LINES.append(([V((side * 0.04, -0.155, -0.15)), V((side * 0.11, -0.12, -0.10)), V((side * 0.15, -0.06, 0.01))], 0.022, 0.011))
ARM_LINES.append(([V((-0.09, -0.335, -0.09)), V((0.0, -0.352, -0.11)), V((0.09, -0.335, -0.09))], 0.012, 0.007))
arm_surf = kit.Surface(arm)
arm_snap = []
for pts, width, depth in ARM_LINES:
    line = arm_surf.line(pts, 18)
    kit.groove(arm, line, width, depth, depth * 0.35)
    arm_snap.append(line)
ARM_PLATES = [((0.0, 0.140, 0.090), 0.082, 0.074, 0.045, 31), ((0.0, 0.050, 0.170), 0.070, 0.064, 0.036, 32),
              ((0.085, 0.125, -0.050), 0.045, 0.048, 0.026, 33), ((-0.085, 0.125, -0.050), 0.045, 0.048, 0.026, 34),
              ((0.130, -0.445, 0.040), 0.038, 0.066, 0.026, 35), ((-0.130, -0.445, 0.040), 0.038, 0.066, 0.026, 36),
              ((0.0, -0.215, 0.130), 0.048, 0.058, 0.026, 37)]
arm_collar = []
for at, a, c, thick, seed in ARM_PLATES:
    p, n = arm_surf.near(at)
    u, w = frame_at(n)
    for k in range(9):
        ang = math.tau * k / 9
        q, _ = arm_surf.near(p + w * math.cos(ang) * a * 1.04 + u * math.sin(ang) * c * 1.04)
        arm_collar.append((q, max(0.015, min(a, c) * 0.48), min(a, c) * 0.15))
kit.bumps(arm, arm_collar)
ARM_VEINS = [
    [(0.010, -0.420, 0.140), (0.070, -0.360, 0.090), (0.095, -0.270, 0.060), (0.090, -0.190, 0.085), (0.050, -0.115, 0.125)],
    [(-0.020, -0.420, 0.140), (-0.090, -0.385, 0.060), (-0.110, -0.470, -0.080), (-0.070, -0.530, -0.090)],
    [(0.030, 0.095, 0.140), (0.100, 0.015, 0.125), (0.130, -0.060, 0.080)],
    [(-0.030, 0.095, 0.140), (-0.110, 0.030, 0.110), (-0.140, -0.055, 0.050), (-0.120, -0.115, -0.050)],
    [(0.020, -0.470, 0.130), (0.085, -0.505, 0.050), (0.095, -0.560, -0.050)],
]
arm_surf = kit.Surface(arm)
ARM_VEINS = [jagged(pts, 300 + k, 0.012) for k, pts in enumerate(ARM_VEINS)]
arm_veins = [polyline(arm_surf, pts) for pts in ARM_VEINS]
for line in arm_veins:
    kit.groove(arm, line, 0.012, 0.0105, 0.0042)
kit.noise_skin(arm, 13, 0.0032, 83)
kit.noise_skin(arm, 46, 0.0012, 84)
kit.decimate(arm, 2600)
arm_surf = kit.Surface(arm)
for at, a, c, thick, seed in ARM_PLATES:
    stone_plate(batch, arm_surf, at, a, c, thick, seed)
for at, direction, length, count, spread, seed in (((0.0, 0.150, 0.040), (0.0, 0.92, 0.40), 0.190, 7, 0.75, 41),
                                                   ((0.0, -0.405, 0.135), (0.0, -0.18, 1.0), 0.120, 5, 0.70, 42)):
    p, n = arm_surf.near(at)
    geode_cluster(batch, tiny, p, direction, length, count, spread, seed)
for pts in ARM_VEINS:
    glow_vein(tiny, arm_surf, pts, 0.0044)
# poings de cristal : des éclats sur les phalanges, et de gros ongles de pierre
for k, at in enumerate(knuckles):
    p, n = arm_surf.near(at)
    out = V((n.x * 0.4, min(n.y, 0.0) - 0.10, -1.0)).normalized()
    gem(batch, 'cristal', p - out * 0.008, out, 0.052 + 0.014 * (k % 2), 0.0145, 5, k * 1.3)
for base, tip, r in nails:
    sc.claw(tiny, 'griffe', base, tip, r, 0.006, 6)


def arm_coil(mat, y0, y1, turns, radius, off, n_points=44, sides=4):
    pts = [sc.ring_point(arm_surf, y0 + (y1 - y0) * i / (n_points - 1), math.tau * turns * i / (n_points - 1), off, (0.0, 0.012)) for i in range(n_points)]
    kit.tube(batch, mat, pts, radius, sides, 1.0, 0.0, 1.0)


arm_coil('cuir_grotte', -0.340, -0.395, 2.7, 0.0140, 0.008, 40, 4)
arm_coil('cuir_grotte', -0.540, -0.575, 2.2, 0.0120, 0.008, 36, 4)

arm_objs = [arm] + batch.objects('a')
small_a = tiny.objects('petit_a')
arm_objs += small_a

# =============================================================================
# Jambe : genouillère d'ardoise, cristaux au mollet, bandes de cuir, pied trapu
# =============================================================================
leg_vol = sc.balls([
    ((0.0, -0.030, 0.0), (0.175, 0.150, 0.180)),
    ((0.0, -0.165, -0.004), (0.150, 0.142, 0.158)),
    ((0.0, -0.305, -0.022), (0.124, 0.114, 0.132)),
    ((0.0, -0.420, 0.016), (0.130, 0.128, 0.138)),
    ((0.0, -0.525, 0.012), (0.108, 0.100, 0.114)),
])
leg_vol += sc.chain([(0.0, -0.53, 0.012, 0.106, 0.09, 0.110), (0.0, -0.625, -0.005, 0.104, 0.068, 0.116)], 4)
foot_vol, toe_nails = sc.foot(3, 1.02, 1.08, -0.705)
leg = sc.skin('derme_jambe', leg_vol + foot_vol, 0.0065, smooth=3)
forme.paint(leg, kit.material('derme_jambe'))
leg_surf = kit.Surface(leg)
for pts, width, depth in (([V((-0.09, -0.228, -0.12)), V((0.0, -0.215, -0.15)), V((0.09, -0.228, -0.12))], 0.012, 0.006),
                          ([V((0.14, -0.06, 0.06)), V((0.12, -0.20, 0.12)), V((0.09, -0.31, 0.11))], 0.020, 0.009),
                          ([V((-0.14, -0.06, 0.06)), V((-0.12, -0.20, 0.12)), V((-0.09, -0.31, 0.11))], 0.020, 0.009)):
    kit.groove(leg, leg_surf.line(pts, 16), width, depth, depth * 0.35)
LEG_PLATES = [((0.0, -0.300, -0.150), 0.092, 0.084, 0.016, 51), ((0.0, -0.455, -0.130), 0.054, 0.082, 0.010, 52),
              ((0.0, -0.105, -0.165), 0.076, 0.050, 0.009, 53), ((0.0, -0.350, 0.150), 0.042, 0.052, 0.008, 54)]
leg_collar = []
leg_surf = kit.Surface(leg)
for at, a, c, thick, seed in LEG_PLATES:
    p, n = leg_surf.near(at)
    u, w = frame_at(n)
    for k in range(9):
        ang = math.tau * k / 9
        q, _ = leg_surf.near(p + w * math.cos(ang) * a * 1.04 + u * math.sin(ang) * c * 1.04)
        leg_collar.append((q, max(0.014, min(a, c) * 0.45), min(a, c) * 0.14))
kit.bumps(leg, leg_collar)
LEG_VEINS = [[(0.025, -0.450, 0.135), (0.080, -0.380, 0.100), (0.100, -0.290, 0.080), (0.095, -0.180, 0.105)],
             [(-0.025, -0.450, 0.135), (-0.085, -0.500, 0.070), (-0.090, -0.560, 0.0)]]
leg_surf = kit.Surface(leg)
LEG_VEINS = [jagged(pts, 400 + k, 0.012) for k, pts in enumerate(LEG_VEINS)]
for line in [polyline(leg_surf, pts) for pts in LEG_VEINS]:
    kit.groove(leg, line, 0.012, 0.0100, 0.0040)
kit.noise_skin(leg, 13, 0.0032, 85)
kit.noise_skin(leg, 46, 0.0012, 86)
kit.decimate(leg, 1900)
leg_surf = kit.Surface(leg)
for at, a, c, thick, seed in LEG_PLATES:
    stone_plate(batch, leg_surf, at, a, c, thick, seed)
p, n = leg_surf.near((0.0, -0.435, 0.160))
geode_cluster(batch, tiny, p, (0.0, 0.10, 1.0), 0.090, 5, 0.75, 55)
for pts in LEG_VEINS:
    glow_vein(tiny, leg_surf, pts, 0.0040)
for k, (y0, turns) in enumerate(((-0.520, 2.3), (-0.580, 1.6))):
    pts = [sc.ring_point(leg_surf, y0 - 0.028 * i / 39, math.tau * turns * i / 39 + k, 0.008) for i in range(40)]
    kit.tube(batch, 'cuir_grotte', pts, 0.0125, 4, 1.0, 0.0, 1.0)
kit.lathe(batch, 'metal_or', sc.ring_point(leg_surf, -0.548, 0.0, 0.022) + V((0, -0.008, 0)), (0, 0, -1), [(0.028, 0.0, 0.2), (0.024, 0.012, 0.9), (0.0, 0.016, 1.0)], 9)
for base, tip, r in toe_nails:
    sc.claw(tiny, 'griffe', base, tip, r * 1.1, 0.008, 6)

leg_objs = [leg] + batch.objects('l')
small_l = tiny.objects('petit_l')
leg_objs += small_l

# =============================================================================
# Peinture
# =============================================================================
DERME = ['derme']
LIMBS = ['derme_bras', 'derme_jambe']
marks = []
for s in SIDES:
    e = eye_at(s)
    marks.append({'type': 'patch', 'on': DERME, 'center': (e.x, e.y, -0.335), 'radius': 0.055, 'color': (46, 32, 62), 'soft': 0.85, 'opacity': 0.72, 'squash': (1.15, 0.85, 1.0)})
    marks.append({'type': 'patch', 'on': DERME, 'center': (s * 0.130, 1.570, -0.29), 'radius': 0.075, 'color': (146, 124, 132), 'soft': 0.9, 'opacity': 0.55})
    marks.append({'type': 'stripe', 'on': DERME, 'line': [V((s * 0.022, 1.690, -0.340)), V((s * 0.070, 1.710, -0.362)), V((s * 0.125, 1.706, -0.325))], 'width': 0.018, 'color': (150, 142, 158), 'opacity': 0.55, 'taper': 0.7, 'ragged': 0.4})
    for y0, y1, x0, x1 in ((1.70, 1.89, 0.19, 0.35), (1.67, 1.82, 0.20, 0.33)):
        marks.append({'type': 'stripe', 'on': ['derme'], 'line': [V((s * x0, y0, -0.10)), V((s * x1, y1, -0.06))], 'width': 0.034, 'color': (132, 76, 114), 'opacity': 0.55, 'taper': 0.9})
    marks.append({'type': 'stripe', 'on': ['derme'], 'line': [V((s * 0.20, 1.69, -0.11)), V((s * 0.36, 1.89, -0.055))], 'width': 0.0042, 'color': (70, 40, 70), 'opacity': 0.75, 'taper': 0.8})
    marks.append({'type': 'stripe', 'on': ['derme'], 'line': [V((s * 0.21, 1.67, -0.11)), V((s * 0.33, 1.78, -0.075))], 'width': 0.0038, 'color': (70, 40, 70), 'opacity': 0.7, 'taper': 0.8})
for tag, line in snapped:
    if tag in ('front', 'patte', 'cerne', 'nez', 'menton', 'arete', 'cou'):
        marks.append({'type': 'stripe', 'on': DERME, 'line': line, 'width': 0.0058 if tag in ('front', 'patte', 'arete') else 0.009, 'color': (54, 44, 62), 'opacity': 0.55, 'taper': 0.9, 'ragged': 0.5})
    else:
        marks.append({'type': 'stripe', 'on': DERME, 'line': line, 'width': 0.012, 'color': (58, 50, 68), 'opacity': 0.34, 'taper': 0.9, 'ragged': 0.6})
# halo autour des veines : la pierre chauffée, violette
for line in vein_lines:
    marks.append({'type': 'stripe', 'on': DERME, 'line': line, 'width': 0.030, 'color': (92, 40, 130), 'opacity': 0.55, 'taper': 0.8, 'ragged': 0.55})
    marks.append({'type': 'stripe', 'on': DERME, 'line': line, 'width': 0.012, 'color': (40, 22, 58), 'opacity': 0.82, 'taper': 0.8, 'ragged': 0.35})
for line in arm_veins:
    marks.append({'type': 'stripe', 'on': ['derme_bras'], 'line': line, 'width': 0.028, 'color': (92, 40, 130), 'opacity': 0.55, 'taper': 0.8, 'ragged': 0.55})
    marks.append({'type': 'stripe', 'on': ['derme_bras'], 'line': line, 'width': 0.011, 'color': (40, 22, 58), 'opacity': 0.82, 'taper': 0.8, 'ragged': 0.35})
for pts in LEG_VEINS:
    line = polyline(leg_surf, pts)
    marks.append({'type': 'stripe', 'on': ['derme_jambe'], 'line': line, 'width': 0.026, 'color': (92, 40, 130), 'opacity': 0.52, 'taper': 0.8, 'ragged': 0.55})
# au pied de chaque plaque, la chair durcie et ombrée
for at, a, c, thick, seed in plate_at:
    q = body_surf.near(at)[0]
    marks.append({'type': 'patch', 'on': DERME, 'center': tuple(q), 'radius': max(a, c) * 1.55, 'color': (44, 36, 54), 'soft': 0.55, 'opacity': 0.72, 'ragged': 0.4})
for at, a, c, thick, seed in ARM_PLATES:
    q = arm_surf.near(at)[0]
    marks.append({'type': 'patch', 'on': ['derme_bras'], 'center': tuple(q), 'radius': max(a, c) * 1.5, 'color': (44, 36, 54), 'soft': 0.55, 'opacity': 0.70, 'ragged': 0.4})
for at, a, c, thick, seed in LEG_PLATES:
    q = leg_surf.near(at)[0]
    marks.append({'type': 'patch', 'on': ['derme_jambe'], 'center': tuple(q), 'radius': max(a, c) * 1.5, 'color': (44, 36, 54), 'soft': 0.55, 'opacity': 0.70, 'ragged': 0.4})
# fissures de la roche dans la peau
CRACKS = [[(0.16, 1.20, -0.34), (0.20, 1.12, -0.32), (0.17, 1.05, -0.33)], [(-0.24, 1.31, -0.29), (-0.29, 1.24, -0.27), (-0.27, 1.17, -0.29)],
          [(0.31, 1.22, 0.12), (0.34, 1.10, 0.10), (0.30, 0.98, 0.14)], [(-0.10, 0.88, 0.22), (-0.18, 0.82, 0.19)],
          [(0.02, 1.71, -0.19), (0.05, 1.68, -0.26)], [(-0.12, 1.55, -0.24), (-0.15, 1.49, -0.22)], [(0.12, 1.40, -0.24), (0.17, 1.37, -0.18)]]
for pts in CRACKS:
    line = [body_surf.near(q)[0] for q in kit.curve(pts, 8)]
    marks.append({'type': 'crack', 'on': DERME, 'line': line, 'width': 0.0036, 'color': (30, 20, 38), 'jitter': 0.022, 'opacity': 0.9})
for line in WAX_RUNS:
    snapped_wax = [body_surf.near(q)[0] for q in kit.curve(line, 10)]
    marks.append({'type': 'stripe', 'on': DERME, 'line': snapped_wax, 'width': 0.016, 'color': (206, 184, 142), 'opacity': 0.94, 'taper': 0.55, 'ragged': 0.45})
    marks.append({'type': 'patch', 'on': DERME, 'center': tuple(snapped_wax[-1]), 'radius': 0.022, 'color': (206, 184, 142), 'soft': 0.25, 'opacity': 0.94, 'ragged': 0.2})
marks += [
    {'type': 'patch', 'on': DERME, 'center': (0.0, 1.455, -0.30), 'radius': 0.11, 'color': (52, 18, 36), 'soft': 0.3, 'opacity': 0.95, 'squash': (1.2, 0.22, 0.75), 'ragged': 0.1},
    {'type': 'stripe', 'on': DERME, 'line': kit.curve(lip_up, 22), 'width': 0.014, 'color': (110, 70, 100), 'opacity': 0.75, 'taper': 0.6},
    {'type': 'stripe', 'on': DERME, 'line': kit.curve(lip_low, 22), 'width': 0.020, 'color': (114, 72, 102), 'opacity': 0.75, 'taper': 0.6},
    {'type': 'patch', 'on': DERME, 'center': (0.0, 1.556, -0.41), 'radius': 0.062, 'color': (128, 86, 112), 'soft': 0.8, 'opacity': 0.55},
    {'type': 'speckle', 'on': DERME, 'color': (42, 34, 56), 'scale': 23, 'size': 0.28, 'amount': 0.26, 'opacity': 0.46},
    {'type': 'growth', 'on': DERME, 'color': (56, 50, 66), 'color2': (78, 70, 86), 'amount': 0.40, 'up': 0.0, 'scale': 10, 'grain': 46, 'opacity': 0.42, 'seed': 77},
    {'type': 'speckle', 'on': DERME, 'color': (168, 158, 168), 'scale': 36, 'size': 0.20, 'amount': 0.20, 'opacity': 0.55},
    {'type': 'growth', 'on': DERME, 'color': (150, 130, 96), 'color2': (172, 152, 116), 'amount': 0.24, 'up': 0.55, 'scale': 11, 'grain': 90, 'opacity': 0.75},
    {'type': 'growth', 'on': DERME, 'color': (74, 66, 88), 'color2': (92, 80, 104), 'amount': 0.30, 'up': -0.2, 'scale': 7, 'below': 1.0, 'opacity': 0.55},
    {'type': 'speckle', 'on': LIMBS, 'color': (42, 34, 56), 'scale': 23, 'size': 0.28, 'amount': 0.26, 'opacity': 0.46},
    {'type': 'growth', 'on': LIMBS, 'color': (56, 50, 66), 'color2': (78, 70, 86), 'amount': 0.40, 'up': 0.0, 'scale': 10, 'grain': 46, 'opacity': 0.42, 'seed': 78},
    {'type': 'speckle', 'on': LIMBS, 'color': (168, 158, 168), 'scale': 36, 'size': 0.20, 'amount': 0.20, 'opacity': 0.55},
    {'type': 'growth', 'on': ['derme_bras'], 'color': (150, 130, 96), 'color2': (172, 152, 116), 'amount': 0.24, 'up': 0.55, 'scale': 11, 'grain': 90, 'above': -0.2, 'opacity': 0.75},
    {'type': 'patch', 'on': ['derme_bras'], 'center': (0.0, -0.73, -0.02), 'radius': 0.17, 'color': (86, 74, 96), 'soft': 0.9, 'opacity': 0.55},
    {'type': 'patch', 'on': ['derme_jambe'], 'center': (0.0, -0.70, -0.10), 'radius': 0.28, 'color': (84, 72, 92), 'soft': 0.7, 'opacity': 0.65, 'squash': (1.0, 0.25, 1.2)},
]
for p, r in placed_warts:
    marks.append({'type': 'patch', 'on': DERME, 'center': tuple(p), 'radius': r, 'color': (188, 172, 180), 'soft': 0.6, 'opacity': 0.6, 'ragged': 0.2})
for line in arm_snap:
    marks.append({'type': 'stripe', 'on': ['derme_bras'], 'line': line, 'width': 0.008, 'color': (58, 50, 68), 'opacity': 0.42, 'taper': 0.9, 'ragged': 0.5})
for k_pos in knuckles:
    marks.append({'type': 'patch', 'on': ['derme_bras'], 'center': tuple(k_pos), 'radius': 0.032, 'color': (110, 80, 130), 'soft': 0.8, 'opacity': 0.6})
# pièces : une marque frappée au centre (les pierres ont leurs filons plus bas)
for c, radius in coin_faces:
    marks.append({'type': 'patch', 'on': ['metal_or'], 'center': tuple(c), 'radius': radius * 0.36, 'color': (92, 60, 16), 'soft': 0.35, 'opacity': 0.8, 'ragged': 0.3})
marks += [{'type': 'speckle', 'on': ['ardoise'], 'color': (118, 90, 156), 'scale': 20, 'size': 0.30, 'amount': 0.22, 'opacity': 0.55},
          {'type': 'growth', 'on': ['ardoise'], 'color': (138, 120, 90), 'color2': (168, 150, 112), 'amount': 0.24, 'up': 0.5, 'scale': 14, 'grain': 90, 'opacity': 0.7}]

recipes = {
    'derme': {'kind': 'skin', 'low': (86, 80, 88), 'high': (142, 134, 140), 'scale': 5.0, 'spots': 20, 'belly': (0.82, 1.32, (162, 146, 138)), 'seed': 21},
    'derme_bras': {'kind': 'skin', 'low': (84, 78, 86), 'high': (138, 130, 136), 'scale': 5.0, 'spots': 20, 'seed': 22},
    'derme_jambe': {'kind': 'skin', 'low': (80, 74, 82), 'high': (132, 124, 132), 'scale': 5.0, 'spots': 20, 'seed': 23},
    'ardoise': {'kind': 'stone', 'low': (30, 28, 40), 'high': (92, 88, 104), 'cells': 24, 'seed': 31},
    'cristal': {'kind': 'crystal', 'low': (66, 28, 104), 'high': (222, 172, 255), 'seed': 32},
    'lueur_amethyste': {'kind': 'glow', 'low': (74, 44, 214), 'high': (114, 78, 255)},
    'lueur_veine': {'kind': 'glow', 'low': (64, 30, 190), 'high': (96, 56, 236)},
    'lueur_violet': {'kind': 'glow', 'low': (122, 86, 255), 'high': (164, 134, 255)},
    'lueur_flamme': {'kind': 'glow', 'low': (216, 74, 6), 'high': (250, 146, 28)},
    'cire': {'kind': 'gradient', 'low': (150, 118, 82), 'high': (216, 190, 142), 'scale': 40},
    'meche': {'kind': 'flat', 'low': (30, 22, 18), 'high': (60, 44, 32)},
    'metal_or': {'kind': 'metal', 'low': (92, 62, 20), 'high': (176, 134, 58), 'rust': ((78, 66, 40), 0.42)},
    'metal_fer': {'kind': 'metal', 'low': (58, 56, 62), 'high': (128, 122, 118), 'rust': ((134, 70, 34), 0.46)},
    'fer_rouille': {'kind': 'metal', 'low': (92, 58, 40), 'high': (178, 120, 72), 'rust': ((168, 88, 36), 0.55)},
    'cuir_grotte': {'kind': 'leather', 'low': (52, 36, 30), 'high': (110, 78, 56)},
    'cuir_sombre': {'kind': 'leather', 'low': (38, 28, 30), 'high': (84, 62, 58)},
    'fourrure': {'kind': 'fur', 'low': (44, 34, 36), 'high': (138, 114, 106)},
    'corde': {'kind': 'cloth', 'low': (108, 88, 58), 'high': (170, 146, 100), 'weave': 200},
    'bois_mine': {'kind': 'wood', 'low': (62, 42, 26), 'high': (136, 100, 62), 'axis': 1},
    'croc': {'kind': 'bone', 'low': (108, 80, 52), 'high': (216, 202, 164), 'bands': 0.14, 'count': 40},
    'griffe': {'kind': 'bone', 'low': (32, 26, 36), 'high': (112, 96, 118), 'bands': 0.06},
    'oeil': {'kind': 'flat', 'low': (22, 16, 34), 'high': (46, 34, 66)},
    'noir': {'kind': 'flat', 'low': (12, 10, 16), 'high': (30, 24, 34)},
    'reflet': {'kind': 'glow', 'low': (244, 238, 255), 'high': (255, 255, 255)},
    'langue': {'kind': 'gradient', 'low': (88, 42, 70), 'high': (132, 62, 96)},
}
SMALL = small_c + small_a + small_l
FACE_BOOST = [('derme_corps', lambda c: (c[:, 1] > 1.34) & (c[:, 2] < -0.09) & (np.abs(c[:, 0]) < 0.25), 1.75),
              ('oreille', lambda c: np.ones(len(c), bool), 1.30)]
sc.finish({'troll_corps': body_objs, 'troll_bras': arm_objs, 'troll_jambe': leg_objs}, 'monstres', recipes, marks,
          small=SMALL, boost=FACE_BOOST)

# =============================================================================
# Massue : une poutre de mine coiffée d'une géode
# =============================================================================
forme.clear()
batch, tiny = sc.Batch(), sc.Batch()
rnd = random.Random(77)

# la poutre équarrie
kit.tube(batch, 'bois_mine', [V((0, -0.262, 0)), V((0, 0.20, 0.004)), V((0, 0.62, -0.003)), V((0, 1.02, 0))], [0.040, 0.046, 0.052, 0.062], 4, 0.92, 0.0, 1.0)
for y, r in ((-0.245, 0.049), (0.335, 0.062), (0.905, 0.068)):
    kit.torus(batch, 'metal_fer', (0, y, 0), (0, 1, 0), r, 0.0145, 8, 4)
    for k in range(4):
        a = math.tau * k / 4
        d = V((math.cos(a), 0, math.sin(a)))
        kit.rivet(tiny, 'metal_fer', V((0, y, 0)) + d * (r + 0.012), d, 0.0095)
# des crampons de rail en travers de la poutre
for k, (y, a) in enumerate(((0.52, 0.4), (0.67, 2.1), (0.80, 3.9), (0.46, 5.2))):
    d = V((math.cos(a), 0, math.sin(a)))
    base = V((0, y, 0)) + d * 0.030
    kit.tube(batch, 'metal_fer', [base, base + d * 0.075], [0.0125, 0.0105], 4, 1.0, 0.0, 1.0)
    kit.spike(batch, 'metal_fer', base + d * 0.075, base + d * 0.125, 0.0105, 4, 0.2, 1.0)
    kit.spike(tiny, 'metal_fer', V((0, y, 0)) - d * 0.040, V((0, y, 0)) - d * 0.080, 0.0140, 4, 0.2, 1.0)
# la poignée de cuir
grip = [V((math.cos(math.tau * 8.0 * t) * 0.046, -0.19 + 0.40 * t, math.sin(math.tau * 8.0 * t) * 0.046)) for t in [i / 80 for i in range(81)]]
kit.tube(batch, 'cuir_grotte', grip, 0.0138, 3, 0.7)
for y in (-0.205, 0.228):
    kit.torus(batch, 'cuir_grotte', (0, y, 0), (0, 1, 0), 0.053, 0.015, 8, 5)
kit.tube(tiny, 'cuir_grotte', kit.curve([V((0.03, -0.29, 0.0)), V((0.11, -0.40, 0.02)), V((0.07, -0.52, 0.0)), V((0.02, -0.40, -0.02)), V((-0.02, -0.29, 0))], 14), 0.0090, 4)

# la géode : une boule de roche fendue, l'intérieur hérissé d'améthystes
HEAD = V((0.0, 1.215, 0.0))
OPEN = V((0.38, 0.89, -0.22)).normalized()
lumps = [(HEAD, (0.215, 0.222, 0.205))]
for k in range(12):
    d = V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
    if d.dot(OPEN) > 0.55:
        continue
    lumps.append((HEAD + d * 0.155, (rnd.uniform(0.07, 0.11),) * 3))
cavity = sc.cutter([forme.ball(HEAD + OPEN * 0.150, (0.168, 0.168, 0.168))], 0.009)
rock = sc.skin('roche_geode', sc.balls(lumps), 0.012, [cavity], smooth=1)
kit.noise_skin(rock, 16, 0.010, 91)
kit.decimate(rock, 900)
forme.paint(rock, kit.material('roche_geode'))
rock_surf = kit.Surface(rock)
# les cristaux de l'intérieur
u = OPEN.orthogonal().normalized()
w = OPEN.cross(u)
cav_c = HEAD + OPEN * 0.150
for ring, (count, tilt, length, rad) in enumerate(((1, 0.0, 0.130, 0.030), (6, 0.55, 0.105, 0.022), (10, 1.00, 0.080, 0.017))):
    for k in range(count):
        a = math.tau * k / max(count, 1) + ring
        v = (-OPEN * math.cos(tilt) + (u * math.cos(a) + w * math.sin(a)) * math.sin(tilt)).normalized()
        base = cav_c + v * 0.158
        gem(batch, 'cristal', base, -v, length * rnd.uniform(0.75, 1.15), rad * rnd.uniform(0.85, 1.15), 5, rnd.uniform(0, 1))
for k in range(9):
    a = math.tau * k / 9 + 0.3
    v = (-OPEN * math.cos(0.75) + (u * math.cos(a) + w * math.sin(a)) * math.sin(0.75)).normalized()
    gem(tiny, 'lueur_amethyste', cav_c + v * 0.156, -v, rnd.uniform(0.050, 0.075), 0.010, 5, a)
gem(tiny, 'lueur_amethyste', cav_c - OPEN * 0.160, OPEN, 0.085, 0.024, 6, 0.2)
# des grappes qui percent la croûte
for k, (d, length) in enumerate((((-0.85, 0.20, 0.15), 0.150), ((-0.20, 0.55, 0.85), 0.125), ((0.10, -0.15, -1.0), 0.110), ((-0.35, 0.90, -0.30), 0.135))):
    d = V(d).normalized()
    hit = rock_surf.cast(HEAD + d * 0.6, HEAD)
    p, n = hit if hit else (HEAD + d * 0.21, d)
    geode_cluster(batch, tiny, p, d, length, 5, 0.7, 500 + k)
# chaîne serrée sous la tête
coil = [V((math.cos(t * math.tau * 1.6) * 0.080, 0.940 + 0.072 * t, math.sin(t * math.tau * 1.6) * 0.080)) for t in [i / 60 for i in range(61)]]
sc.chain_links(batch, 'metal_fer', coil, 0.040, 0.0090)

club_objs = [rock] + batch.objects('m')
small_m = tiny.objects('petit_m')
club_objs += small_m
sc.lay(club_objs)

# bandes d'agate autour de la fente (les motifs s'écrivent en coordonnées couchées)
club_marks = []


def rim_ring(radius, along, color, width, opacity):
    ring = [sc.laid(HEAD + OPEN * along + (u * math.cos(math.tau * i / 40) + w * math.sin(math.tau * i / 40)) * radius) for i in range(41)]
    club_marks.append({'type': 'stripe', 'on': ['roche_geode'], 'line': ring, 'width': width, 'color': color, 'opacity': opacity, 'ragged': 0.35})


rim_ring(0.158, 0.138, (226, 216, 232), 0.014, 0.95)
rim_ring(0.174, 0.112, (146, 92, 170), 0.012, 0.95)
rim_ring(0.189, 0.090, (232, 208, 180), 0.0085, 0.90)
rim_ring(0.200, 0.064, (110, 70, 130), 0.0075, 0.80)
rim_ring(0.135, 0.170, (170, 120, 210), 0.014, 0.92)
club_marks += [{'type': 'speckle', 'on': ['roche_geode'], 'color': (60, 52, 62), 'scale': 17, 'size': 0.40, 'amount': 0.30, 'opacity': 0.7},
               {'type': 'growth', 'on': ['roche_geode'], 'color': (138, 120, 90), 'color2': (168, 150, 112), 'amount': 0.24, 'up': 0.4, 'scale': 12, 'grain': 90, 'opacity': 0.7}]
club_recipes = {
    'roche_geode': {'kind': 'stone', 'low': (72, 64, 66), 'high': (146, 134, 128), 'cells': 16, 'seed': 41},
    'cristal': recipes['cristal'], 'lueur_amethyste': recipes['lueur_amethyste'], 'metal_fer': recipes['metal_fer'],
    'cuir_grotte': recipes['cuir_grotte'], 'bois_mine': {'kind': 'wood', 'low': (62, 42, 26), 'high': (136, 100, 62), 'axis': 2},
}
sc.finish({'massue_troll': club_objs}, 'armes', club_recipes, club_marks, small=small_m, size=1024, ao_distance=0.12)
