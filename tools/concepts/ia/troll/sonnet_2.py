"""Troll 2 de sonnet, « Le Naufrageur » : un troll de la côte à peau de phoque, mufle de morse
à longues défenses gravées, ouïes et nageoires, crête d'épines sur l'échine, bernacles, moules,
algues, filet de pêche à flotteurs de verre lumineux, lanterne de navire, harpons brisés dans le
dos, voile déchirée en pagne et une ancre rouillée en guise de massue.

python sonnet_2.py <copie du jeu> <dossier de sortie> [--brouillon]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sonnet_commun as sc
from sonnet_commun import V, UP, SIDES, forme, kit, painter, np, mirror

forme.clear()
rnd = random.Random(21)
batch, tiny = sc.Batch(), sc.Batch()

EYE_Y, EYE_Z, EYE_X = 1.624, -0.327, 0.100


def eye_at(s):
    return V((s * EYE_X, EYE_Y, EYE_Z))


def clump(surf, centre, count, size, spread, seed):
    """Positions d'une grappe : un gros, puis les autres serrés autour, jusqu'à se toucher."""
    r = random.Random(seed)
    c, n = surf.near(centre)
    u = n.orthogonal().normalized()
    w = n.cross(u)
    out = [(c, size)]
    tries = 0
    while len(out) < count and tries < 400:
        tries += 1
        rad = size * r.uniform(0.38, 0.82)
        a, d = r.uniform(0, math.tau), r.uniform(0.6, 1.0) * spread * math.sqrt(r.random()) + size * 0.55
        q, _ = surf.near(c + (u * math.cos(a) + w * math.sin(a)) * d)
        if all((q - o).length > (rad + ro) * 0.80 for o, ro in out):
            out.append((q, rad))
    return out


# =============================================================================
# Torse et tête
# =============================================================================
torso = sc.balls([
    ((0.0, 0.745, 0.02), (0.31, 0.155, 0.265)),
    ((0.0, 0.87, -0.065), (0.365, 0.205, 0.31)),
    ((0.0, 1.00, -0.090), (0.405, 0.245, 0.345)),   # la panse
    ((0.0, 1.17, -0.015), (0.405, 0.235, 0.305)),
    ((0.0, 1.285, -0.02), (0.395, 0.19, 0.275)),
    ((0.0, 1.375, 0.085), (0.425, 0.225, 0.285)),
    ((0.0, 1.22, 0.13), (0.355, 0.29, 0.235)),
    ((0.0, 1.49, -0.04), (0.235, 0.175, 0.22)),     # cou de phoque, très épais
])
for s in SIDES:
    torso += sc.balls([
        ((s * 0.165, 1.265, -0.195), (0.17, 0.115, 0.095), (0, 0, s * 0.14)),
        ((s * 0.395, 1.39, 0.025), (0.19, 0.175, 0.20)),
        ((s * 0.225, 1.50, 0.03), (0.175, 0.105, 0.17), (0, 0, -s * 0.35)),
        ((s * 0.305, 1.11, 0.075), (0.14, 0.21, 0.155)),
        ((s * 0.155, 0.755, 0.12), (0.17, 0.13, 0.15)),
    ])

head = sc.balls([
    ((0.0, 1.668, -0.110), (0.192, 0.138, 0.182)),  # crâne large et plat
    ((0.0, 1.590, -0.040), (0.180, 0.150, 0.165)),
    ((0.0, 1.660, -0.232), (0.150, 0.068, 0.096)),
    ((0.0, 1.414, -0.230), (0.180, 0.084, 0.150)),  # mâchoire
    ((0.0, 1.374, -0.300), (0.112, 0.056, 0.074)),  # menton
    ((0.0, 1.565, -0.320), (0.084, 0.062, 0.068)),
])
for s in SIDES:
    head += sc.balls([
        ((s * 0.148, 1.527, -0.232), (0.084, 0.086, 0.092)),
        ((s * 0.152, 1.462, -0.150), (0.086, 0.092, 0.092)),
        ((s * 0.104, 1.615, -0.268), (0.070, 0.056, 0.078)),     # pourtour de l'œil
        ((s * 0.070, 1.505, -0.352), (0.090, 0.064, 0.072)),     # les deux coussins du mufle
        ((s * 0.186, 1.590, -0.090), (0.040, 0.095, 0.050)),     # bourrelet des nageoires
    ])
    head.append(sc.curve_tube('derme', [mirror((0.014, 1.662, -0.350), s), mirror((0.075, 1.674, -0.368), s),
                                         mirror((0.135, 1.668, -0.335), s), mirror((0.180, 1.638, -0.268), s)],
                              [0.020, 0.031, 0.027, 0.016], 12, 1.0, 26))
nose = [sc.curve_tube('derme', [(0.0, 1.665, -0.330), (0.0, 1.610, -0.375), (0.0, 1.568, -0.392)], [0.018, 0.028, 0.030], 12, 1.0, 18)]
nose += sc.balls([((0.0, 1.568, -0.393), (0.052, 0.036, 0.036))])
for s in SIDES:
    nose += sc.balls([((s * 0.030, 1.560, -0.390), (0.030, 0.026, 0.030))])
lip_low = [(-0.152, 1.446, -0.262), (-0.092, 1.414, -0.348), (0.0, 1.398, -0.376), (0.092, 1.414, -0.348), (0.152, 1.446, -0.262)]
lips = [sc.curve_tube('derme', lip_low, [0.016, 0.026, 0.028, 0.026, 0.016], 10, 1.0, 30)]

sockets = sc.cutter([forme.ball((s * EYE_X, EYE_Y + 0.001, -0.368), (0.040, 0.029, 0.044)) for s in SIDES])
nostrils = sc.cutter([forme.ball((s * 0.022, 1.566, -0.428), (0.007, 0.022, 0.020), (0, 0, s * 0.55)) for s in SIDES])
mouth_parts = []
for i in range(9):
    x = -0.128 + 0.032 * i
    mouth_parts.append(forme.ball((x, 1.434 + 0.75 * x * x, -0.338 + 4.0 * x * x), (0.032, 0.024, 0.072)))
mouth = sc.cutter(mouth_parts)

body = sc.skin('derme_corps', torso + head + nose + lips, 0.0062, [sockets, nostrils, mouth], smooth=3)
lids = []
for s in SIDES:
    lids += sc.lid_tubes('derme', eye_at(s), s, 0.027, 0.58, 0.56, 0.0165, 0.0105, 0.006)
body = sc.skin('derme_corps', [body] + lids, 0.0058, smooth=1)
forme.paint(body, kit.material('derme'))

# --- sculpture ----------------------------------------------------------------
LINES = []
for s in SIDES:
    LINES.append(('pec', [mirror((0.02, 1.155, -0.37), s), mirror((0.16, 1.14, -0.34), s), mirror((0.28, 1.18, -0.27), s)], 0.024, 0.014))
    # ouïes : trois fentes de chaque côté du cou
    for k in range(3):
        LINES.append(('ouie', [mirror((0.225 - 0.004 * k, 1.545 - 0.040 * k, -0.075 + 0.035 * k), s),
                               mirror((0.238 - 0.004 * k, 1.500 - 0.040 * k, -0.050 + 0.035 * k), s),
                               mirror((0.232 - 0.004 * k, 1.462 - 0.040 * k, -0.030 + 0.035 * k), s)], 0.011, 0.012))
    LINES.append(('pli_nez', [mirror((0.045, 1.572, -0.39), s), mirror((0.112, 1.545, -0.36), s), mirror((0.150, 1.497, -0.30), s), mirror((0.140, 1.458, -0.29), s)], 0.011, 0.008))
    LINES.append(('cerne', [mirror((0.055, 1.600, -0.355), s), mirror((0.100, 1.588, -0.362), s), mirror((0.145, 1.604, -0.33), s)], 0.008, 0.006))
    LINES.append(('patte', [mirror((0.140, 1.635, -0.33), s), mirror((0.172, 1.640, -0.29), s)], 0.006, 0.005))
    LINES.append(('flanc', [mirror((0.32, 1.06, -0.20), s), mirror((0.42, 1.03, -0.04), s)], 0.016, 0.009))
    LINES.append(('flanc', [mirror((0.31, 0.985, -0.22), s), mirror((0.40, 0.955, -0.07), s)], 0.016, 0.009))
LINES += [
    ('sternum', [(0.0, 1.35, -0.30), (0.0, 1.25, -0.35), (0.0, 1.16, -0.36)], 0.022, 0.012),
    ('ventre', [(-0.30, 1.060, -0.33), (-0.13, 0.995, -0.42), (0.0, 0.978, -0.44), (0.13, 0.995, -0.42), (0.30, 1.060, -0.33)], 0.030, 0.010),
    ('ventre', [(-0.27, 0.900, -0.32), (-0.11, 0.862, -0.40), (0.0, 0.852, -0.41), (0.11, 0.862, -0.40), (0.27, 0.900, -0.32)], 0.026, 0.009),
    ('nuque', [(-0.20, 1.56, 0.12), (0.0, 1.555, 0.18), (0.20, 1.56, 0.12)], 0.016, 0.012),
    ('nuque', [(-0.22, 1.50, 0.16), (0.0, 1.49, 0.22), (0.22, 1.50, 0.16)], 0.018, 0.013),
    ('front', [(-0.11, 1.720, -0.29), (-0.03, 1.730, -0.32), (0.04, 1.726, -0.32), (0.11, 1.718, -0.29)], 0.008, 0.006),
    ('front', [(-0.08, 1.745, -0.27), (0.0, 1.755, -0.29), (0.08, 1.745, -0.27)], 0.007, 0.005),
    ('mufle', [(0.0, 1.548, -0.43), (0.0, 1.505, -0.43), (0.0, 1.455, -0.40)], 0.012, 0.012),
    ('menton', [(-0.06, 1.366, -0.358), (0.0, 1.356, -0.368), (0.06, 1.366, -0.358)], 0.008, 0.006),
]
surf = kit.Surface(body)
snapped = []
for tag, pts, width, depth in LINES:
    line = surf.line(pts, 22)
    kit.groove(body, line, width, depth, depth * 0.40)
    snapped.append((tag, line))
WARTS = [((0.060, 1.56, -0.41), 0.010), ((-0.15, 1.56, -0.29), 0.014), ((0.11, 1.72, -0.24), 0.016), ((-0.05, 1.77, -0.21), 0.012),
         ((0.33, 1.30, -0.20), 0.020), ((-0.26, 0.95, -0.36), 0.018), ((0.17, 0.86, -0.38), 0.012)]
placed_warts = sc.warts(body, WARTS)
sc.warts(body, [((0.0, 0.93, -0.44), 0.050)], -0.8)

# emplacements des bernacles : la peau fait un bourrelet sous chacune
CLUSTERS = [((-0.385, 1.545, 0.09), 0.125, 13, 0.036), ((-0.27, 1.53, 0.20), 0.085, 5, 0.026), ((0.17, 1.45, 0.35), 0.10, 8, 0.030),
            ((0.42, 1.50, 0.08), 0.075, 5, 0.026), ((-0.155, 1.735, -0.03), 0.050, 3, 0.018), ((-0.37, 1.04, 0.12), 0.07, 4, 0.024)]
barnacle_spots = []
surf0 = kit.Surface(body)
barnacle_spots += clump(surf0, V((-0.175, 1.690, -0.190)), 5, 0.019, 0.030, 53)
for k, (c, spread, count, size) in enumerate(CLUSTERS):
    barnacle_spots += clump(surf0, V(c), count, size * 1.12, spread * 0.62, 40 + k)
kit.bumps(body, [(p, r * 1.7, r * 0.30) for p, r in barnacle_spots])
kit.noise_skin(body, 12, 0.0030, 71)
kit.noise_skin(body, 44, 0.0011, 72)

FACE = lambda p: (p[:, 1] > 1.34) & (p[:, 2] < -0.09) & (np.abs(p[:, 0]) < 0.25)
sc.decimate_region(body, FACE, 6200)
sc.decimate_region(body, lambda p: ~FACE(p), 3600)
body_surf = kit.Surface(body)


# =============================================================================
# Bernacles et moules
# =============================================================================
def barnacle(b, b_dark, p, n, r, sides=None):
    """Un gland de mer : cône aux pans inégaux, penché, ouverture irrégulière au fond sombre."""
    sides = sides or (7 if r > 0.022 else 5)
    jit = random.Random(int(abs(p[0]) * 9973 + abs(p[1]) * 7919 + abs(p[2]) * 6113 + r * 1e5))
    n = V(n).normalized()
    u = n.orthogonal().normalized()
    w = n.cross(u)
    lean = (u * jit.uniform(-1, 1) + w * jit.uniform(-1, 1)) * 0.22
    axis = (n + lean).normalized()
    base = V(p) - n * r * 0.38
    ridge = [jit.uniform(0.82, 1.16) for _ in range(sides)]
    lip = [jit.uniform(-0.22, 0.20) for _ in range(sides)]
    verts, grads = [], []
    for level, (scale, height, g) in enumerate(((1.12, 0.0, 0.0), (0.84, 0.62, 0.35), (0.56, 1.08, 0.85), (0.36, 0.78, 0.45))):
        for k in range(sides):
            a = math.tau * k / sides
            rr = r * scale * ridge[k] * (1.0 if level < 3 else 0.95)
            h = r * (height + (lip[k] if level >= 2 else 0.0))
            verts.append(base + (u * math.cos(a) + w * math.sin(a)) * rr + axis * h)
            grads.append(g)
    faces = []
    for j in range(3):
        for k in range(sides):
            a0, b0 = j * sides + k, j * sides + (k + 1) % sides
            faces.append((a0, b0, b0 + sides, a0 + sides))
    b.add('bernacle', verts, faces, grads)
    kit.lathe(b_dark, 'noir_bernacle', base + axis * r * 0.70, axis, [(r * 0.38, 0.0, 0.0), (r * 0.08, r * 0.14, 1.0)], sides)


def mussel(p, n, direction, size):
    n = V(n).normalized()
    d = V(direction)
    d = (d - n * d.dot(n)).normalized()
    side = n.cross(d)
    c = V(p) + n * size * 0.14 + d * size * 0.15
    kit.ball(batch, 'moule', c, (size * 0.38, size, size * 0.24), 6, 5, axes=[side, d, n])


for p, r in barnacle_spots:
    q, n = body_surf.near(p)
    barnacle(batch, tiny, q, n, r)
for k, (c, count) in enumerate((((-0.42, 1.44, 0.14), 7), ((0.24, 1.34, 0.38), 6), ((0.44, 1.42, 0.05), 3))):
    for i in range(count):
        p, n = body_surf.near(V(c) + V((rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05))))
        mussel(p, n, (rnd.uniform(-0.6, 0.6), -1.0, rnd.uniform(-0.3, 0.6)), rnd.uniform(0.028, 0.044))

# =============================================================================
# Visage : yeux, défenses gravées, vibrisses, dents
# =============================================================================
for s in SIDES:
    sc.eyeball(tiny, eye_at(s) + V((0, -0.001, 0.001)), 0.0268, s, iris='lueur_mer', iris_size=0.80, slit=0.28)
kit.ball(tiny, 'langue', (0.0, 1.412, -0.306), (0.072, 0.014, 0.062), 10, 6)

TUSK_PATHS = []
tusk_batch = sc.Batch()
for s in SIDES:
    path = [(s * 0.066, 1.466, -0.388), (s * 0.082, 1.376, -0.434), (s * 0.104, 1.272, -0.424), (s * 0.102, 1.178 if s > 0 else 1.208, -0.382)]
    kit.horn(tusk_batch, 'ivoire_morse', path, 0.029, 0.006 if s > 0 else 0.011, 10, 18, 0.0, 0.0, 1.0)
    TUSK_PATHS.append((path, 0.029, 0.006 if s > 0 else 0.011))
tusks = tusk_batch.objects('defense')
tusk_marks = []
for ob, (path, r0, r1) in zip(tusks[:1], TUSK_PATHS[:1]):
    pass
tusk_surf = kit.Surface(tusks[0])
for index, (path, r0, r1) in enumerate(TUSK_PATHS):
    pts = kit.curve(path, 24)
    frames = kit.frames(pts)
    radius = [r0 + (r1 - r0) * (i / 23) ** 0.9 for i in range(24)]

    def on_tusk(i, a):
        t, n, b = frames[i]
        return pts[i] + (n * math.cos(a) + b * math.sin(a)) * radius[i]
    for turn in (0.0, math.pi):
        line = [tusk_surf.near(on_tusk(i, turn + i * 0.55))[0] for i in range(4, 19)]
        tusk_marks.append({'type': 'stripe', 'on': ['ivoire_morse'], 'line': line, 'width': 0.0030, 'color': (58, 40, 24), 'opacity': 0.82, 'taper': 0.4, 'ragged': 0.2})
    for i in (3, 5, 20):
        ring = [tusk_surf.near(on_tusk(i, a * math.tau / 14))[0] for a in range(15)]
        tusk_marks.append({'type': 'stripe', 'on': ['ivoire_morse'], 'line': ring, 'width': 0.0032, 'color': (58, 40, 24), 'opacity': 0.8, 'ragged': 0.15})
    for i in range(7, 18, 3):
        for a0 in (1.4, 4.4):
            dot = tusk_surf.near(on_tusk(i, a0 + i * 0.55 + 0.9))[0]
            tusk_marks.append({'type': 'patch', 'on': ['ivoire_morse'], 'center': tuple(dot), 'radius': 0.0058, 'color': (58, 40, 24), 'soft': 0.3, 'opacity': 0.85, 'ragged': 0.1})

# vibrisses : des rangées de poils raides et courbes sur les coussins du mufle
follicles = []
for s in SIDES:
    for row, (y, count, ln) in enumerate(((1.532, 5, 0.052), (1.506, 6, 0.070), (1.479, 5, 0.060))):
        for k in range(count):
            a = 0.0 + 1.35 * (k + 0.5 * (row % 2) * 0.6) / count
            hit = body_surf.cast((s * (0.072 + 0.20 * math.sin(a)), y, -0.55 + 0.25 * (1 - math.cos(a))), (s * 0.072, y, -0.34))
            if not hit:
                continue
            p, n = hit
            d = (n * 0.8 + V((s * 0.65, -0.35 - 0.12 * row, 0.0))).normalized()
            reach = ln * rnd.uniform(0.85, 1.2)
            mid = p + d * reach * 0.58
            tip = p + d * reach * 0.92 - UP * reach * 0.46
            kit.tube(tiny, 'vibrisse', kit.curve([p - n * 0.004, mid, tip], 6), [0.0031, 0.0021, 0.0005], 3, 1.0, 0.0, 1.0)
            follicles.append(p)

# petites dents pointues du bas
for i, x in enumerate((-0.098, -0.072, -0.048, -0.024, 0.0, 0.024, 0.048, 0.072, 0.098)):
    b = V((x, 1.414 + 0.70 * x * x, -0.362 + 3.9 * x * x))
    h = (0.030, 0.019, 0.034, 0.021, 0.026)[i % 5]
    kit.spike(tiny, 'ivoire', b - V((0, 0.006, 0)), b + V((x * 0.04, h, 0.002)), 0.0085, 5, 0.3, 1.0)

# =============================================================================
# Nageoires des oreilles et crête
# =============================================================================
for s in SIDES:
    bases = [(s * 0.186, 1.676, -0.096), (s * 0.202, 1.636, -0.084), (s * 0.208, 1.590, -0.078), (s * 0.204, 1.545, -0.084), (s * 0.192, 1.505, -0.100)]
    tips = [(s * 0.318, 1.812, -0.072), (s * 0.432, 1.738, -0.004), (s * 0.480, 1.630, 0.030), (s * 0.440, 1.522, 0.002), (s * 0.322, 1.432, -0.060)]
    sc.fin(batch, 'nageoire', 'epine', bases, tips, 0.0112, 0.30, 0.030 * s, 4, 3)
    if s > 0:
        kit.torus(tiny, 'metal_laiton', (0.356, 1.500, -0.024), (0.35, 0.3, -1.0), 0.028, 0.0062, 14, 6)

CREST = []
for x, z, h in ((0.0, -0.170, 0.038), (0.0, -0.105, 0.108), (0.0, -0.030, 0.140)):
    p = body_surf.top(x, z)
    CREST.append((p, V((0, 1.0, 0.35)).normalized(), h))
for y, h in ((1.625, 0.115), (1.52, 0.135), (1.41, 0.150), (1.29, 0.135), (1.17, 0.110), (1.05, 0.080), (0.95, 0.055)):
    hit = body_surf.cast((0.0, y, 1.5), (0.0, y, 0.0))
    p, n = hit if hit else (V((0, y, 0.35)), V((0, 0, 1)))
    CREST.append((p, (n * 0.75 + V((0, 0.62, 0))).normalized(), h))
bases = [p - d * 0.012 for p, d, h in CREST]
tips = [p + d * h for p, d, h in CREST]
sc.fin(batch, 'nageoire', 'epine', bases, tips, 0.0125, 0.30, 0.0, 4, 3)
# bourrelet de peau à la base de la crête
ridge = [p - d * 0.004 for p, d, h in CREST]
sc_ridge = sc.Batch()
kit.tube(sc_ridge, 'derme', kit.curve(ridge, 40), [0.016, 0.030, 0.032, 0.026, 0.008], 8, 1.0, 0.0, 1.0)
ridge_ob = sc_ridge.objects('echine')[0]
kit.decimate(ridge_ob, 500)

# =============================================================================
# Algues
# =============================================================================
def kelp_from(start, waypoints, width, seed, snap=0.028, bladders=2):
    """Lanière qui part d'un point et suit la peau en tombant, puis pend, avec ses vésicules."""
    p0 = V(start)
    pts = [p0]
    for k, q in enumerate(waypoints):
        c, n = body_surf.near(q)
        pts.append(c + n * snap if k < len(waypoints) - 1 else V(q))
    sc.kelp(batch, 'algue', pts, width, 0.030, 10, seed)
    path = kit.curve(pts, 11)
    r = random.Random(seed * 7)
    for i in range(bladders):
        at = path[3 + 3 * i + r.randrange(2)]
        side = V((r.uniform(-1, 1), r.uniform(-0.2, 0.2), r.uniform(-1, 1))).normalized()
        c, n = body_surf.near(at)
        kit.ball(tiny, 'vesicule', at + n * 0.010 + side * width * 0.6, (0.014, 0.019, 0.014), 6, 4)


k = 0
for s in SIDES:
    for x0, y0, z0, dx, dy, dz, ln, w, bl in (
            (0.13, 1.74, -0.05, 0.19, -1.0, 0.16, 0.48, 0.040, 2), (0.07, 1.78, -0.01, 0.13, -1.0, 0.26, 0.56, 0.034, 2),
            (0.12, 1.69, 0.06, 0.22, -1.0, 0.22, 0.60, 0.030, 1), (0.04, 1.71, 0.09, 0.05, -1.0, 0.32, 0.52, 0.034, 1),
            (0.19, 1.62, -0.03, 0.15, -1.0, -0.17, 0.52, 0.030, 2), (0.17, 1.66, -0.01, 0.12, -1.0, -0.12, 0.40, 0.022, 1),
            (0.19, 1.57, 0.03, 0.22, -1.0, 0.04, 0.38, 0.024, 1)):
        k += 1
        start = body_surf.near((s * x0, y0, z0))[0]
        kelp_from(start, [(s * (x0 + dx * 0.45), y0 + dy * ln * 0.20, z0 + dz * 0.55), (s * (x0 + dx * 0.85), y0 + dy * ln * 0.50, z0 + dz * 0.95),
                          (s * (x0 + dx * 1.05), y0 + dy * ln * 0.82, z0 + dz * 1.05), (s * (x0 + dx * 1.10), y0 + dy * ln * 1.10, z0 + dz * 0.95)], w, k + 3, bladders=bl)

# =============================================================================
# Filet de pêche en travers du torse, flotteurs de liège et de verre
# =============================================================================
def surface_band(ctrl, n=48):
    path = kit.curve(ctrl, n)
    centres = [body_surf.near(p) for p in path]

    def point(u, v, off):
        f = min(max(u, 0.0), 1.0) * (n - 1)
        i = min(int(f), n - 2)
        t = f - i
        c = centres[i][0].lerp(centres[i + 1][0], t)
        nn = centres[i][1].lerp(centres[i + 1][1], t).normalized()
        tan = (centres[min(i + 2, n - 1)][0] - centres[max(i - 1, 0)][0]).normalized()
        q = c + nn.cross(tan).normalized() * v
        co, no = body_surf.near(q)
        return co + no * off
    return point


def net(ctrl, width, cells, borders=True):
    point = surface_band(ctrl)
    du = 1.0 / cells
    for k in range(-1, cells + 1):
        for way in (-1.0, 1.0):
            pts = []
            for i in range(8):
                t = i / 7
                u = k * du + 2.0 * du * t
                if -0.01 <= u <= 1.01:
                    pts.append(point(u, (t - 0.5) * width * way, 0.010))
            if len(pts) > 2:
                kit.tube(tiny, 'corde_filet', pts, 0.0046, 3, 1.0, 0.2, 0.9)
            if way > 0:
                for t in (0.25, 0.5, 0.75):
                    u = k * du + 2.0 * du * t
                    if 0.0 <= u <= 1.0:
                        sc.knot(tiny, 'corde_filet', point(u, (t - 0.5) * width, 0.011), 0.0095)
    if borders:
        for side in (-0.5, 0.5):
            kit.tube(tiny, 'corde_filet', [point(i / 26, side * width, 0.012) for i in range(27)], 0.0086, 4, 1.0, 0.0, 0.8)
    return point


front = net([(-0.35, 1.54, -0.02), (-0.27, 1.37, -0.31), (-0.08, 1.19, -0.42), (0.11, 1.03, -0.46), (0.28, 0.89, -0.35), (0.37, 0.82, -0.08)], 0.205, 8)
back = net([(-0.27, 1.55, 0.10), (-0.20, 1.38, 0.34), (-0.02, 1.18, 0.42), (0.18, 1.0, 0.36), (0.34, 0.86, 0.16), (0.39, 0.82, -0.02)], 0.19, 6)


def cork_float(at, axis):
    kit.lathe(batch, 'liege', V(at) - V(axis).normalized() * 0.030, axis, [(0.010, 0.0, 0.0), (0.026, 0.010, 0.3), (0.030, 0.030, 0.6), (0.026, 0.050, 0.85), (0.010, 0.060, 1.0)], 8)


for u in (0.16, 0.34, 0.66, 0.84):
    a, b = front(u - 0.03, -0.1025, 0.030), front(u + 0.03, -0.1025, 0.030)
    cork_float(a.lerp(b, 0.5), b - a)


def glass_float(at, r, cord_to):
    c = V(at)
    kit.ball(tiny, 'lueur_mer_doux', c, r, 14, 10)
    kit.ball(tiny, 'reflet', c + V((-r * 0.45, r * 0.45, -r * 0.70)), r * 0.14, 5, 3)
    for axis in ((0, 1, 0), (1, 0, 0.3), (0.2, 0.3, 1)):
        kit.torus(tiny, 'corde_filet', c, axis, r * 1.02, 0.0062, 12, 4)
    kit.torus(tiny, 'corde_filet', c + V((0, r * 1.05, 0)), (0, 0, 1), 0.012, 0.0062, 8, 4)
    kit.tube(tiny, 'corde_filet', kit.curve([cord_to, V(cord_to).lerp(c + V((0, r * 1.1, 0)), 0.55) + V((0, 0, -0.008)), c + V((0, r * 1.08, 0))], 6), 0.0065, 3)


hang = front(0.60, 0.1025, 0.016)
glass_float(body_surf.near(hang + V((0.02, -0.085, -0.02)))[0] + V((0, 0, -0.050)), 0.056, hang)
hang = back(0.40, -0.095, 0.016)
glass_float(body_surf.near(hang + V((-0.04, -0.09, 0.02)))[0] + V((0, 0, 0.048)), 0.048, hang)

# =============================================================================
# Étoile de mer accrochée au flanc
# =============================================================================
centre, cn = body_surf.near((-0.258, 1.062, -0.36))
u = cn.orthogonal().normalized()
w = cn.cross(u)
u = (UP - cn * UP.dot(cn)).normalized()
w = cn.cross(u)
for k in range(5):
    a = math.tau * k / 5 + 0.12
    d = u * math.cos(a) + w * math.sin(a)
    pts = []
    for i, t in enumerate((0.010, 0.050, 0.092, 0.132)):
        q, n = body_surf.near(centre + d * t + (u * -math.sin(a) + w * math.cos(a)) * 0.012 * (i ** 1.6) / 4)
        pts.append(q + n * (0.012 - 0.002 * i))
    kit.tube(batch, 'etoile', pts, [0.034, 0.024, 0.014, 0.004], 6, 0.55, 0.0, 1.0)
    for i in (1, 2):
        kit.spike(tiny, 'etoile_pois', pts[i] + cn * 0.007, pts[i] + cn * 0.018, 0.0052, 4)
kit.ball(batch, 'etoile', centre + cn * 0.010, (0.026, 0.026, 0.017), 8, 6, axes=[u, w, cn])

# =============================================================================
# Ceinture de cordage, voile déchirée, lanterne
# =============================================================================
BELT_Y = 0.810
sc.rope_ring(batch, 'corde', body_surf, BELT_Y, 0.03, 0.018, 0.0205, 0.014, 1.75, 28, 5)
knot = body_surf.around(BELT_Y - 0.03, -0.12) + V((0.0, 0.0, -0.035))
for k, (axis, r) in enumerate((((0.2, 0.3, 1.0), 0.034), ((1.0, 0.2, 0.4), 0.030), ((0.0, 1.0, 0.3), 0.028))):
    kit.torus(batch, 'corde', knot + V((0, -k * 0.004, 0)), axis, r, 0.015, 12, 5)
for dx in (-0.028, 0.030):
    kit.tube(batch, 'corde', kit.curve([knot, knot + V((dx, -0.09, -0.012)), knot + V((dx * 1.6, -0.19, 0.0))], 7), [0.017, 0.015, 0.013], 5)
    for j in range(4):
        sc.hanging(tiny, 'corde_filet', knot + V((dx * 1.6 + rnd.uniform(-0.008, 0.008), -0.19, rnd.uniform(-0.008, 0.008))), 0.055, 0.0055, (0, 0, 0), 0.010, j, 3, 3)

front_flap, front_grid = sc.flap(body_surf, tiny, 'voile', 'pan_avant', -0.60, 0.56, BELT_Y - 0.02, 0.43, 0.030, 0.17, 31, 6, 8, 0.055, 0.015, 'corde')
back_flap, back_grid = sc.flap(body_surf, tiny, 'voile', 'pan_arriere', math.pi - 0.72, math.pi + 0.66, BELT_Y - 0.02, 0.46, 0.028, 0.17, 47, 6, 8, 0.060, 0.015, 'corde')
patch = sc.patch_on(tiny, 'cuir_marin', 'piece_voile', front_grid, (2, 3, 4), (2, 3, 4), (0, 0, -1))

# lanterne de navire à la hanche gauche, allumée
lp = body_surf.around(0.655, -0.95) + V((-0.075, 0, -0.045))
kit.lathe(batch, 'metal_laiton', lp + V((0, -0.082, 0)), (0, 1, 0), [(0.030, 0.0, 0.0), (0.058, 0.012, 0.4), (0.054, 0.028, 0.8)], 10)
kit.lathe(tiny, 'lueur_ambre', lp + V((0, -0.055, 0)), (0, 1, 0), [(0.038, 0.0, 0.0), (0.046, 0.045, 0.6), (0.036, 0.095, 1.0)], 10)
kit.lathe(batch, 'metal_laiton', lp + V((0, 0.038, 0)), (0, 1, 0), [(0.052, 0.0, 0.0), (0.056, 0.012, 0.4), (0.030, 0.038, 0.7), (0.012, 0.056, 1.0)], 10)
for k in range(4):
    a = math.tau * (k + 0.5) / 4
    d = V((math.cos(a), 0, math.sin(a)))
    kit.tube(tiny, 'metal_laiton', [lp + d * 0.052 + V((0, -0.058, 0)), lp + d * 0.056 + V((0, -0.012, 0)), lp + d * 0.052 + V((0, 0.040, 0))], 0.0060, 4)
kit.torus(tiny, 'metal_laiton', lp + V((0, 0.108, 0)), (0, 0, 1), 0.018, 0.0055, 12, 5)
kit.tube(tiny, 'corde_filet', kit.curve([body_surf.around(BELT_Y, -0.95) + V((-0.02, 0, -0.02)), lp + V((0.015, 0.15, -0.005)), lp + V((0, 0.125, 0))], 7), 0.0075, 4)

# =============================================================================
# Harpons brisés plantés dans le dos
# =============================================================================
def harpoon(entry, direction, length, seed):
    r = random.Random(seed)
    p, n = body_surf.near(entry)
    d = V(direction).normalized()
    end = p + d * length
    kit.tube(batch, 'bois_flotte', [p - d * 0.05, p + d * length * 0.5, end], [0.024, 0.022, 0.020], 7, 1.0, 0.0, 1.0)
    for k in range(5):
        off = V((r.uniform(-0.012, 0.012), r.uniform(-0.012, 0.012), r.uniform(-0.012, 0.012)))
        kit.spike(tiny, 'bois_eclats', end + off - d * 0.006, end + off + d * r.uniform(0.02, 0.055), 0.0085, 4, 0.2, 1.0)
    kit.torus(batch, 'metal_rouille', p + d * 0.045, d, 0.030, 0.0095, 12, 5)
    kit.torus(batch, 'derme', p + n * 0.004, n, 0.034, 0.016, 12, 6)
    q = p + d * length * 0.62
    for k in range(3):
        kit.torus(tiny, 'corde_filet', q + d * 0.016 * k, d, 0.027, 0.0068, 10, 4)
    kit.tube(tiny, 'corde_filet', kit.curve([q, q + V((0.015, -0.06, 0.03)), q + V((0.02, -0.17, 0.02))], 7), [0.0068, 0.0065, 0.005], 3)


harpoon((0.21, 1.40, 0.32), (0.42, 0.66, 0.62), 0.40, 3)
harpoon((-0.20, 1.13, 0.34), (-0.40, 0.35, 0.85), 0.27, 4)

corps = [body, front_flap, back_flap, patch, ridge_ob] + tusks + batch.objects('c')
small_c = tiny.objects('petit_c')
corps += small_c

# =============================================================================
# Bras : nageoire au coude, bernacles, fers brisés, cordage au poignet
# =============================================================================
arm_vol = sc.balls([
    ((0.0, 0.005, 0.0), (0.170, 0.162, 0.172)),
    ((0.0, -0.075, -0.006), (0.142, 0.135, 0.150)),
    ((0.0, -0.180, -0.014), (0.118, 0.140, 0.124)),
    ((0.0, -0.290, 0.012), (0.106, 0.115, 0.108)),
    ((0.0, -0.345, 0.012), (0.100, 0.095, 0.104)),
    ((0.0, -0.430, -0.004), (0.136, 0.125, 0.138)),
    ((0.0, -0.500, -0.006), (0.124, 0.118, 0.126)),
])
arm_vol += sc.chain([(0.0, -0.50, -0.004, 0.114, 0.100, 0.114), (0.0, -0.59, 0.014, 0.094, 0.072, 0.096)], 5)
hand_vol, nails, knuckles = sc.fist(0.037, 0.074)
arm = sc.skin('derme_bras', arm_vol + hand_vol, 0.0062, smooth=3)
forme.paint(arm, kit.material('derme_bras'))
ARM_LINES = []
for side in (-1, 1):
    ARM_LINES.append(([V((side * 0.14, -0.10, -0.02)), V((side * 0.13, -0.20, 0.0)), V((side * 0.11, -0.29, 0.02))], 0.022, 0.010))
    ARM_LINES.append(([V((side * 0.11, -0.37, -0.08)), V((side * 0.09, -0.46, -0.11)), V((side * 0.05, -0.54, -0.10))], 0.020, 0.008))
    ARM_LINES.append(([V((side * 0.04, -0.155, -0.15)), V((side * 0.11, -0.12, -0.10)), V((side * 0.15, -0.06, 0.01))], 0.022, 0.010))
ARM_LINES.append(([V((-0.09, -0.335, -0.09)), V((0.0, -0.352, -0.11)), V((0.09, -0.335, -0.09))], 0.012, 0.007))
arm_surf = kit.Surface(arm)
arm_snap = []
for pts, width, depth in ARM_LINES:
    line = arm_surf.line(pts, 18)
    kit.groove(arm, line, width, depth, depth * 0.35)
    arm_snap.append(line)
arm_spots = []
for k, (c, spread, count, size) in enumerate((((0.0, 0.13, 0.04), 0.12, 8, 0.028), ((0.0, -0.40, 0.11), 0.07, 3, 0.020))):
    arm_spots += clump(kit.Surface(arm), V(c), count, size * 1.1, spread * 0.6, 90 + k)
kit.bumps(arm, [(p, r * 1.7, r * 0.30) for p, r in arm_spots])
kit.noise_skin(arm, 12, 0.0030, 73)
kit.noise_skin(arm, 44, 0.0011, 74)
kit.decimate(arm, 2200)
arm_surf = kit.Surface(arm)
for p, r in arm_spots:
    q, n = arm_surf.near(p)
    barnacle(batch, tiny, q, n, r)
# nageoire du coude (côté arrière : la même à gauche et à droite)
bases, tips = [], []
for y, h, lean in ((-0.215, 0.075, 0.02), (-0.300, 0.140, 0.04), (-0.390, 0.165, 0.06), (-0.480, 0.110, 0.05), (-0.545, 0.055, 0.03)):
    hit = arm_surf.cast((0.0, y, 1.0), (0.0, y, 0.0))
    p, n = hit if hit else (V((0, y, 0.12)), V((0, 0, 1)))
    bases.append(p - n * 0.010)
    tips.append(p + n * h + V((0, lean, 0)))
sc.fin(batch, 'nageoire', 'epine', bases, tips, 0.0085, 0.28, 0.0, 4, 2)


def arm_coil(mat, y0, y1, turns, radius, off, n_points=44, sides=4):
    pts = []
    for i in range(n_points):
        t = i / (n_points - 1)
        pts.append(sc.ring_point(arm_surf, y0 + (y1 - y0) * t, math.tau * turns * t, off, (0.0, 0.012)))
    kit.tube(batch, mat, pts, radius, sides, 1.0, 0.0, 1.0)


arm_coil('corde_filet', -0.535, -0.580, 3.2, 0.0110, 0.009, 44, 4)
# un fer brisé autour de l'avant-bras, et ses maillons serrés contre la peau
ring = [sc.ring_point(arm_surf, -0.485, math.tau * i / 16, 0.010, (0.0, 0.012)) for i in range(17)]
kit.tube(batch, 'metal_rouille', ring, 0.0170, 6, 0.55, 0.0, 1.0)
for k in range(6):
    a = 0.5 + math.tau * k / 6
    p, n = arm_surf.near((0.20 * math.sin(a), -0.485, 0.012 - 0.20 * math.cos(a)))
    kit.rivet(tiny, 'metal_rouille', p + n * 0.026, n, 0.0095)
chain_pts = []
for i in range(5):
    a = 2.2 + 0.30 * i
    p, n = arm_surf.near((0.20 * math.sin(a), -0.470 + 0.026 * i, 0.012 - 0.20 * math.cos(a)))
    chain_pts.append(p + n * 0.012)
kit.chain(tiny, 'metal_rouille', chain_pts, 0.030, 0.0068)
for base, tip, r in nails:
    sc.claw(tiny, 'corne', base, tip, r, 0.006, 6)
# algues prises dans le cordage
for k in range(3):
    a = -2.3 + k * 0.5
    p, n = arm_surf.near((0.18 * math.sin(a), -0.55, -0.18 * math.cos(a)))
    sc.kelp(batch, 'algue', [p, p + n * 0.02 + V((0, -0.06, 0)), p + n * 0.025 + V((0.01, -0.15, 0.005))], 0.015, 0.012, 6, 60 + k)

arm_objs = [arm] + batch.objects('a')
small_a = tiny.objects('petit_a')
arm_objs += small_a

# =============================================================================
# Jambe : pied palmé, bernacles au genou, cordage à la cheville
# =============================================================================
leg_vol = sc.balls([
    ((0.0, -0.030, 0.0), (0.172, 0.150, 0.178)),
    ((0.0, -0.165, -0.004), (0.152, 0.142, 0.158)),
    ((0.0, -0.305, -0.022), (0.124, 0.112, 0.130)),
    ((0.0, -0.420, 0.016), (0.132, 0.128, 0.140)),
    ((0.0, -0.525, 0.012), (0.112, 0.100, 0.116)),
])
leg_vol += sc.chain([(0.0, -0.53, 0.012, 0.108, 0.09, 0.112), (0.0, -0.625, -0.005, 0.106, 0.068, 0.118)], 4)
foot_vol, toe_nails = sc.foot(4, 1.06, 1.12, -0.705)
leg = sc.skin('derme_jambe', leg_vol + foot_vol, 0.0065, smooth=3)
forme.paint(leg, kit.material('derme_jambe'))
leg_surf = kit.Surface(leg)
for pts, width, depth in (([V((-0.09, -0.262, -0.12)), V((0.0, -0.250, -0.15)), V((0.09, -0.262, -0.12))], 0.012, 0.005),
                          ([V((0.14, -0.06, 0.06)), V((0.12, -0.20, 0.12)), V((0.09, -0.31, 0.11))], 0.020, 0.008),
                          ([V((-0.14, -0.06, 0.06)), V((-0.12, -0.20, 0.12)), V((-0.09, -0.31, 0.11))], 0.020, 0.008)):
    kit.groove(leg, leg_surf.line(pts, 16), width, depth, depth * 0.35)
leg_spots = []
leg_spots += clump(kit.Surface(leg), V((0.0, -0.315, -0.20)), 8, 0.030, 0.045, 95)
kit.bumps(leg, [(p, r * 1.7, r * 0.30) for p, r in leg_spots])
kit.noise_skin(leg, 12, 0.0030, 75)
kit.noise_skin(leg, 44, 0.0011, 76)
kit.decimate(leg, 1600)
leg_surf = kit.Surface(leg)
for p, r in leg_spots:
    q, n = leg_surf.near(p)
    barnacle(batch, tiny, q, n, r)
# palmure entre les orteils
spread = [-0.108 * 1.12, -0.036 * 1.12, 0.036 * 1.12, 0.108 * 1.12]
for a, b in zip(spread, spread[1:]):
    inner = ((a, -0.675, -0.150), (b, -0.675, -0.150))
    outer = ((a * 1.20, -0.692, -0.275), (b * 1.20, -0.692, -0.275))
    sc.membrane(batch, 'nageoire', inner, outer, 3, 2, 0.22, -0.006, 0.2, 0.9, 0.004)
# nageoire sur le mollet
bases, tips = [], []
for y, h in ((-0.335, 0.055), (-0.400, 0.110), (-0.465, 0.095), (-0.530, 0.050)):
    hit = leg_surf.cast((0.0, y, 1.0), (0.0, y, 0.0))
    p, n = hit if hit else (V((0, y, 0.12)), V((0, 0, 1)))
    bases.append(p - n * 0.008)
    tips.append(p + n * h + V((0, 0.028, 0)))
sc.fin(batch, 'nageoire', 'epine', bases, tips, 0.0075, 0.28, 0.0, 3, 2)
pts = [sc.ring_point(leg_surf, -0.522 - 0.040 * i / 47, math.tau * 3.4 * i / 47, 0.008) for i in range(48)]
kit.tube(batch, 'corde_filet', pts, 0.0110, 4, 1.0, 0.0, 1.0)
for base, tip, r in toe_nails:
    sc.claw(tiny, 'corne', base, tip, r, 0.010, 6)

leg_objs = [leg] + batch.objects('l')
small_l = tiny.objects('petit_l')
leg_objs += small_l

# =============================================================================
# Peinture
# =============================================================================
DERME = ['derme']
LIMBS = ['derme_bras', 'derme_jambe']
marks = list(tusk_marks)
for s in SIDES:
    e = eye_at(s)
    marks.append({'type': 'patch', 'on': DERME, 'center': (e.x, e.y, -0.36), 'radius': 0.060, 'color': (22, 34, 46), 'soft': 0.85, 'opacity': 0.50, 'squash': (1.15, 0.8, 1.0)})
    marks.append({'type': 'patch', 'on': DERME, 'center': (s * 0.075, 1.500, -0.42), 'radius': 0.105, 'color': (158, 142, 122), 'soft': 0.6, 'opacity': 0.82, 'squash': (1.0, 0.75, 1.0), 'ragged': 0.25})
    marks.append({'type': 'stripe', 'on': DERME, 'line': [V((s * 0.020, 1.692, -0.352)), V((s * 0.080, 1.708, -0.372)), V((s * 0.140, 1.700, -0.335))], 'width': 0.022, 'color': (132, 156, 154), 'opacity': 0.55, 'taper': 0.7, 'ragged': 0.4})
    # ouïes : intérieur rouge sombre
for tag, line in snapped:
    if tag == 'ouie':
        marks.append({'type': 'stripe', 'on': DERME, 'line': line, 'width': 0.0085, 'color': (116, 38, 40), 'opacity': 0.92, 'taper': 0.85, 'ragged': 0.2})
    elif tag in ('front', 'patte', 'cerne', 'pli_nez', 'menton', 'mufle', 'ventre', 'nuque'):
        marks.append({'type': 'stripe', 'on': DERME, 'line': line, 'width': 0.0062 if tag in ('front', 'patte') else 0.010,
                      'color': (26, 40, 48), 'opacity': 0.26 if tag == 'ventre' else 0.48, 'taper': 0.9, 'ragged': 0.5})
    else:
        marks.append({'type': 'stripe', 'on': DERME, 'line': line, 'width': 0.012, 'color': (30, 46, 56), 'opacity': 0.35, 'taper': 0.9, 'ragged': 0.6})
for p in follicles:
    marks.append({'type': 'patch', 'on': DERME, 'center': tuple(p), 'radius': 0.0095, 'color': (44, 34, 34), 'soft': 0.55, 'opacity': 0.75})
marks += [
    {'type': 'patch', 'on': DERME, 'center': (0.0, 1.436, -0.30), 'radius': 0.12, 'color': (44, 16, 20), 'soft': 0.3, 'opacity': 0.95, 'squash': (1.25, 0.28, 0.75), 'ragged': 0.1},
    {'type': 'stripe', 'on': DERME, 'line': kit.curve(lip_low, 24), 'width': 0.022, 'color': (84, 60, 66), 'opacity': 0.75, 'taper': 0.5},
    {'type': 'patch', 'on': DERME, 'center': (0.0, 1.568, -0.43), 'radius': 0.065, 'color': (70, 58, 62), 'soft': 0.8, 'opacity': 0.6},
    # dos et dessus plus sombres, mouchetures de phoque
    {'type': 'growth', 'on': DERME, 'color': (30, 46, 60), 'color2': (44, 66, 80), 'amount': 0.56, 'up': 0.55, 'scale': 6, 'opacity': 0.55},
    {'type': 'speckle', 'on': DERME, 'color': (20, 32, 42), 'scale': 17, 'size': 0.34, 'amount': 0.34, 'opacity': 0.62},
    {'type': 'speckle', 'on': DERME, 'color': (176, 186, 168), 'scale': 34, 'size': 0.22, 'amount': 0.18, 'opacity': 0.50},
    {'type': 'growth', 'on': DERME, 'color': (64, 104, 60), 'color2': (110, 138, 78), 'amount': 0.22, 'up': 0.1, 'scale': 15, 'below': 1.12, 'opacity': 0.55},
]


def tattoo(line, width=0.0058, opacity=0.78):
    marks.append({'type': 'stripe', 'on': DERME, 'line': line, 'width': width, 'color': (10, 22, 46), 'opacity': opacity, 'taper': 0.5, 'ragged': 0.12})


# tatouages : deux vagues enroulées sur les pectoraux, des points, une rose sur l'épaule
for s in SIDES:
    cx, cy = s * 0.19, 1.275
    spiral = []
    for i in range(40):
        t = i / 39
        a = math.pi * 0.2 + t * math.pi * 3.0
        rr = 0.012 + 0.070 * t
        spiral.append(body_surf.front(cx + s * math.cos(a) * rr, cy + math.sin(a) * rr * 0.85))
    tattoo(spiral)
    tail = [body_surf.front(cx + s * x, cy + y) for x, y in ((0.078, 0.004), (0.11, -0.022), (0.135, -0.050), (0.155, -0.045))]
    tattoo(tail, 0.0052)
    for k in range(5):
        p = body_surf.front(s * (0.07 + 0.036 * k), 1.175 - 0.006 * math.sin(k * 1.4) + 0.008 * k)
        marks.append({'type': 'patch', 'on': DERME, 'center': tuple(p), 'radius': 0.0095, 'color': (10, 22, 46), 'soft': 0.3, 'opacity': 0.8, 'ragged': 0.1})
# manchettes de vagues sur le haut du bras
for y, amp in ((-0.145, 0.017), (-0.205, 0.014)):
    pts = []
    for i in range(49):
        a = math.tau * i / 48
        pts.append(arm_surf.near((0.20 * math.sin(a), y + amp * math.sin(a * 7), -0.20 * math.cos(a)))[0])
    marks.append({'type': 'stripe', 'on': ['derme_bras'], 'line': pts, 'width': 0.0068, 'color': (10, 22, 46), 'opacity': 0.78, 'ragged': 0.12})
for i in range(14):
    a = math.tau * i / 14
    p = arm_surf.near((0.20 * math.sin(a), -0.175, -0.20 * math.cos(a)))[0]
    marks.append({'type': 'patch', 'on': ['derme_bras'], 'center': tuple(p), 'radius': 0.0085, 'color': (10, 22, 46), 'soft': 0.3, 'opacity': 0.8, 'ragged': 0.1})
for line in arm_snap:
    marks.append({'type': 'stripe', 'on': ['derme_bras'], 'line': line, 'width': 0.008, 'color': (30, 46, 56), 'opacity': 0.4, 'taper': 0.9, 'ragged': 0.5})
for k_pos in knuckles:
    marks.append({'type': 'patch', 'on': ['derme_bras'], 'center': tuple(k_pos), 'radius': 0.030, 'color': (150, 150, 130), 'soft': 0.8, 'opacity': 0.55})
marks += [
    {'type': 'speckle', 'on': LIMBS, 'color': (20, 32, 42), 'scale': 17, 'size': 0.34, 'amount': 0.34, 'opacity': 0.62},
    {'type': 'speckle', 'on': LIMBS, 'color': (176, 186, 168), 'scale': 34, 'size': 0.22, 'amount': 0.18, 'opacity': 0.50},
    {'type': 'patch', 'on': ['derme_bras'], 'center': (0.0, -0.73, -0.02), 'radius': 0.17, 'color': (110, 112, 108), 'soft': 0.9, 'opacity': 0.45},
    {'type': 'patch', 'on': ['derme_jambe'], 'center': (0.0, -0.70, -0.10), 'radius': 0.26, 'color': (120, 118, 104), 'soft': 0.7, 'opacity': 0.55, 'squash': (1.0, 0.25, 1.2)},
]
for p, r in placed_warts:
    marks.append({'type': 'patch', 'on': DERME, 'center': tuple(p), 'radius': r * 1.0, 'color': (134, 146, 134), 'soft': 0.6, 'opacity': 0.55, 'ragged': 0.2})
# cicatrices de ventouses : des ronds pâles en file, comme laissés par un poulpe géant
def sucker(surf, centre, r, on):
    c, n = surf.near(centre)
    u = n.orthogonal().normalized()
    w = n.cross(u)
    ring = [surf.near(c + (u * math.cos(math.tau * i / 12) + w * math.sin(math.tau * i / 12)) * r)[0] for i in range(13)]
    marks.append({'type': 'stripe', 'on': [on], 'line': ring, 'width': r * 0.22, 'color': (128, 148, 148), 'opacity': 0.56, 'ragged': 0.55})
    marks.append({'type': 'patch', 'on': [on], 'center': tuple(c), 'radius': r * 0.60, 'color': (40, 46, 58), 'soft': 0.5, 'opacity': 0.60})


for i, (x, y, r) in enumerate(((0.335, 1.33, 0.026), (0.300, 1.26, 0.022), (0.270, 1.195, 0.019), (0.256, 1.130, 0.016), (0.262, 1.068, 0.013))):
    sucker(body_surf, body_surf.front(x, y), r, 'derme')
for i, (a, y, r) in enumerate(((0.35, -0.07, 0.030), (0.10, -0.13, 0.025), (-0.15, -0.19, 0.021), (-0.40, -0.245, 0.017))):
    sucker(arm_surf, V((0.20 * math.sin(a), y, -0.20 * math.cos(a))), r, 'derme_bras')
# bords des bernacles : la peau rougie
for p, r in barnacle_spots:
    marks.append({'type': 'patch', 'on': DERME, 'center': tuple(p), 'radius': r * 1.9, 'color': (100, 76, 80), 'soft': 0.8, 'opacity': 0.55, 'ragged': 0.35})
for s in SIDES:
    for y0, tx, ty, tz in ((1.66, 0.36, 1.775, -0.045), (1.60, 0.43, 1.685, 0.012), (1.555, 0.43, 1.575, 0.014), (1.52, 0.36, 1.475, -0.033)):
        marks.append({'type': 'stripe', 'on': ['nageoire'], 'line': [V((s * 0.21, y0, -0.08)), V((s * tx, ty, tz))], 'width': 0.0065, 'color': (36, 40, 52), 'opacity': 0.55, 'taper': 0.8})
# voile : des raies passées qui suivent les plis, des accrocs et des taches
for grid in (front_grid, back_grid):
    for col in (1, 6):
        marks.append({'type': 'stripe', 'on': ['voile'], 'line': [V(grid[i][col]) for i in range(len(grid))], 'width': 0.026, 'color': (112, 40, 30), 'opacity': 0.74, 'ragged': 0.4})
    for i, j, rad in ((3, 6, 0.030), (5, 2, 0.022), (2, 7, 0.017)):
        marks.append({'type': 'patch', 'on': ['voile'], 'center': tuple(V(grid[i][j])), 'radius': rad, 'color': (52, 40, 30), 'soft': 0.25, 'opacity': 0.90, 'ragged': 0.5})
marks += [{'type': 'speckle', 'on': ['voile'], 'color': (64, 58, 46), 'scale': 8, 'size': 0.62, 'amount': 0.40, 'opacity': 0.6},
          {'type': 'growth', 'on': ['voile'], 'color': (70, 92, 60), 'color2': (110, 122, 84), 'amount': 0.34, 'up': -0.2, 'scale': 12, 'below': 0.55, 'opacity': 0.7}]

recipes = {
    'derme': {'kind': 'skin', 'low': (50, 74, 80), 'high': (88, 110, 110), 'scale': 5.0, 'spots': 20, 'belly': (0.82, 1.34, (172, 170, 146)), 'seed': 11},
    'derme_bras': {'kind': 'skin', 'low': (48, 70, 78), 'high': (84, 106, 108), 'scale': 5.0, 'spots': 20, 'seed': 12},
    'derme_jambe': {'kind': 'skin', 'low': (46, 68, 76), 'high': (80, 102, 104), 'scale': 5.0, 'spots': 20, 'seed': 13},
    'oeil': {'kind': 'flat', 'low': (14, 26, 26), 'high': (30, 52, 46)},
    'lueur_mer': {'kind': 'glow', 'low': (40, 232, 196), 'high': (176, 255, 228)},
    'lueur_mer_doux': {'kind': 'gradient', 'low': (20, 120, 108), 'high': (148, 236, 208)},
    'lueur_ambre': {'kind': 'glow', 'low': (255, 150, 28), 'high': (255, 214, 100)},
    'noir': {'kind': 'flat', 'low': (12, 14, 16), 'high': (26, 28, 32)},
    'reflet': {'kind': 'glow', 'low': (236, 250, 255), 'high': (250, 255, 255)},
    'langue': {'kind': 'gradient', 'low': (92, 44, 60), 'high': (130, 62, 78)},
    'ivoire': {'kind': 'bone', 'low': (140, 118, 82), 'high': (226, 218, 188), 'bands': 0.1},
    'ivoire_morse': {'kind': 'bone', 'low': (182, 156, 108), 'high': (232, 222, 192), 'bands': 0.10, 'count': 46},
    'corne': {'kind': 'bone', 'low': (34, 26, 24), 'high': (138, 118, 94), 'bands': 0.06},
    'vibrisse': {'kind': 'gradient', 'low': (58, 44, 30), 'high': (190, 170, 128), 'scale': 60},
    'vesicule': {'kind': 'gradient', 'low': (74, 78, 24), 'high': (170, 148, 52), 'scale': 30},
    'nageoire': {'kind': 'gradient', 'low': (30, 62, 70), 'high': (188, 112, 70), 'scale': 24},
    'epine': {'kind': 'bone', 'low': (30, 54, 60), 'high': (214, 190, 150), 'bands': 0.3, 'count': 30},
    'bernacle': {'kind': 'bone', 'low': (78, 78, 58), 'high': (172, 164, 134), 'bands': 0.42, 'count': 26},
    'noir_bernacle': {'kind': 'flat', 'low': (60, 42, 34), 'high': (118, 82, 62)},
    'moule': {'kind': 'gradient', 'low': (14, 18, 34), 'high': (70, 84, 120), 'scale': 40},
    'algue': {'kind': 'gradient', 'low': (26, 38, 14), 'high': (140, 126, 44), 'scale': 14},
    'corde': {'kind': 'cloth', 'low': (90, 72, 46), 'high': (152, 128, 84), 'weave': 200},
    'corde_filet': {'kind': 'cloth', 'low': (72, 60, 42), 'high': (132, 112, 76), 'weave': 240},
    'liege': {'kind': 'stone', 'low': (132, 90, 52), 'high': (188, 140, 90), 'cells': 30},
    'etoile': {'kind': 'gradient', 'low': (176, 58, 30), 'high': (240, 142, 66), 'scale': 30},
    'etoile_pois': {'kind': 'flat', 'low': (236, 186, 130), 'high': (248, 214, 164)},
    'voile': {'kind': 'cloth', 'low': (88, 78, 58), 'high': (146, 132, 100), 'weave': 110},
    'cuir_marin': {'kind': 'leather', 'low': (58, 44, 36), 'high': (110, 84, 62)},
    'bois_flotte': {'kind': 'wood', 'low': (58, 42, 30), 'high': (122, 96, 68), 'axis': 1},
    'bois_eclats': {'kind': 'wood', 'low': (126, 98, 64), 'high': (184, 156, 112), 'axis': 1},
    'metal_rouille': {'kind': 'metal', 'low': (50, 52, 56), 'high': (116, 116, 118), 'rust': ((150, 74, 34), 0.60)},
    'metal_laiton': {'kind': 'metal', 'low': (120, 90, 40), 'high': (222, 182, 92), 'rust': ((60, 118, 100), 0.28)},
}
SMALL = small_c + small_a + small_l
FACE_BOOST = [('derme_corps', lambda c: (c[:, 1] > 1.34) & (c[:, 2] < -0.09) & (np.abs(c[:, 0]) < 0.27), 1.75),
              ('defense', lambda c: np.ones(len(c), bool), 1.9)]
sc.finish({'troll_corps': corps, 'troll_bras': arm_objs, 'troll_jambe': leg_objs}, 'monstres', recipes, marks,
          small=SMALL, boost=FACE_BOOST)

# =============================================================================
# Massue : une ancre rouillée, couverte de bernacles, au fût gainé de cordage
# =============================================================================
forme.clear()
batch, tiny = sc.Batch(), sc.Batch()
rnd = random.Random(33)

# le fût et l'organeau (anneau du bas)
kit.tube(batch, 'metal_rouille', [V((0, -0.255, 0)), V((0, 0.30, 0)), V((0, 0.85, 0)), V((0, 1.33, 0))], [0.040, 0.044, 0.050, 0.064], 10, 1.0, 0.0, 1.0)
kit.torus(batch, 'metal_rouille', (0, -0.315, 0), (0, 0, 1), 0.062, 0.020, 16, 7)
kit.lathe(batch, 'metal_rouille', (0, -0.268, 0), (0, 1, 0), [(0.050, 0.0, 0.0), (0.056, 0.018, 0.4), (0.044, 0.040, 0.8)], 10)
# le jas : une poutre de bois cerclée de fer, au-dessus de la main
stock_axis = V((math.cos(0.64), 0.0, math.sin(0.64)))
stock = sc.tube_obj('bois_jas', [V((0, 0.385, 0)) + stock_axis * t for t in (-0.245, -0.12, 0.0, 0.12, 0.245)],
                    [0.034, 0.050, 0.058, 0.050, 0.034], 10)
kit.decimate(stock, 260)
for t in (-0.215, -0.085, 0.085, 0.215):
    kit.torus(batch, 'metal_rouille', V((0, 0.385, 0)) + stock_axis * t, stock_axis, 0.054 - abs(t) * 0.06, 0.009, 14, 5)
# les bras et les pattes : en oblique pour se voir de face comme de côté
arm_axis = V((math.cos(-0.93), 0.0, math.sin(-0.93)))


def anchor_point(x, y):
    return arm_axis * x + V((0, y, 0))


for s in SIDES:
    pts = [anchor_point(s * x, y) for x, y in ((0.0, 1.355), (0.105, 1.345), (0.215, 1.290), (0.295, 1.185), (0.330, 1.055))]
    kit.tube(batch, 'metal_rouille', kit.curve(pts, 16), [0.064, 0.056, 0.048, 0.040, 0.030], 9, 1.0, 0.0, 1.0)
    # la patte : un fer de lance plat au bout du bras
    tip = anchor_point(s * 0.355, 0.905)
    base = anchor_point(s * 0.325, 1.095)
    out = anchor_point(s * 0.455, 1.085)
    inn = anchor_point(s * 0.230, 1.050)
    mid = anchor_point(s * 0.338, 1.045)
    thick = arm_axis.cross(UP).normalized() * 0.026
    verts = [base, out, tip, inn, mid + thick, mid - thick]
    faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
    batch.add('metal_rouille', verts, faces, [0.3, 0.7, 1.0, 0.7, 0.5, 0.5])
kit.spike(batch, 'metal_rouille', (0, 1.33, 0), (0, 1.500, 0), 0.062, 8, 0.4, 1.0)
kit.torus(batch, 'metal_rouille', (0, 1.265, 0), (0, 1, 0), 0.075, 0.018, 14, 6)
# la chaîne enroulée serrée autour du fût
coil = [V((math.cos(t * math.tau * 1.8) * 0.066, 0.52 + 0.55 * t, math.sin(t * math.tau * 1.8) * 0.066)) for t in [i / 80 for i in range(81)]]
sc.chain_links(batch, 'metal_chaine', coil[:], 0.046, 0.0100)
# poignée de cordage
grip_wrap = [V((math.cos(math.tau * 9.0 * t) * 0.047, -0.19 + 0.40 * t, math.sin(math.tau * 9.0 * t) * 0.047)) for t in [i / 90 for i in range(91)]]
kit.tube(batch, 'corde', grip_wrap, 0.0138, 3, 0.7)
for y in (-0.205, 0.225):
    kit.torus(batch, 'corde', (0, y, 0), (0, 1, 0), 0.054, 0.016, 12, 5)


# bernacles et moules sur le bec et les bras
def club_clump(centre, normal, count, size, seed):
    r = random.Random(seed)
    n = V(normal).normalized()
    u = n.orthogonal().normalized()
    w = n.cross(u)
    c = V(centre)
    barnacle(batch, tiny, c, n, size)
    for i in range(count - 1):
        a = math.tau * i / (count - 1) + r.uniform(-0.4, 0.4)
        d = (u * math.cos(a) + w * math.sin(a))
        rad = size * r.uniform(0.40, 0.72)
        barnacle(batch, tiny, c + d * (size + rad) * 0.80 - n * size * 0.10 * r.random(), (n + d * 0.35).normalized(), rad)


side_axis = arm_axis.cross(UP).normalized()
for s, x, y, out, count, size, seed in ((1, 0.155, 1.318, -1, 5, 0.030, 5), (-1, 0.262, 1.235, 1, 5, 0.026, 8), (-1, 0.075, 1.348, -1, 4, 0.024, 11)):
    club_clump(anchor_point(s * x, y) + side_axis * out * 0.040, side_axis * out + V((0, 0.4, 0)), count, size, seed)
club_clump(V((0.040, 1.135, -0.040)), V((0.7, 0.1, -0.7)), 4, 0.022, 14)
# algues prises dans les pattes
for s in SIDES:
    for k in range(3):
        p = anchor_point(s * (0.25 + 0.035 * k), 1.24 - 0.04 * k)
        sc.kelp(batch, 'algue', [p, p + V((s * 0.02, -0.09, 0.015 * (k - 1))), p + V((s * 0.03, -0.20 - 0.03 * k, 0.02 * (k - 1)))], 0.018, 0.012, 7, 70 + k + int(s * 5))
# une dragonne de corde sous la main
kit.tube(tiny, 'corde_filet', kit.curve([V((0.03, -0.31, 0.0)), V((0.09, -0.40, 0.01)), V((0.06, -0.50, 0.0)), V((0.02, -0.40, -0.01)), V((-0.02, -0.31, 0))], 14), 0.0085, 4)

club_objs = [stock] + batch.objects('m')
forme.paint(stock, kit.material('bois_jas'))
small_m = tiny.objects('petit_m')
club_objs += small_m
sc.lay(club_objs)
club_marks = [{'type': 'growth', 'on': ['bois_jas'], 'color': (74, 92, 54), 'color2': (112, 124, 80), 'amount': 0.34, 'up': 0.2, 'scale': 9, 'opacity': 0.8},
              {'type': 'speckle', 'on': ['metal_rouille'], 'color': (86, 118, 92), 'scale': 14, 'size': 0.42, 'amount': 0.22, 'opacity': 0.55}]
club_recipes = {
    'metal_rouille': {'kind': 'metal', 'low': (34, 34, 38), 'high': (84, 80, 76), 'rust': ((122, 58, 26), 0.60)},
    'metal_chaine': {'kind': 'metal', 'low': (48, 48, 54), 'high': (108, 106, 106), 'rust': ((128, 68, 32), 0.36)},
    'bois_jas': {'kind': 'wood', 'low': (58, 40, 26), 'high': (128, 96, 62), 'axis': 0},
    'corde': recipes['corde'], 'corde_filet': recipes['corde_filet'], 'bernacle': recipes['bernacle'],
    'noir_bernacle': recipes['noir_bernacle'], 'algue': recipes['algue'],
}
sc.finish({'massue_troll': club_objs}, 'armes', club_recipes, club_marks, small=small_m, size=1024, ao_distance=0.12)
