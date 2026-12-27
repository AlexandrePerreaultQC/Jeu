"""Propositions de villages, villes et zones : plusieurs vues par proposition.
python scenery.py <dossier> [--only=cote,foret] [--samples=20]"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import forge
from mathutils import Vector
from forge import mat, ball, box, tube, cone, rings, slab, obj

V = lambda *a: Vector(a)
_cache = {}


def stamp(key, fn, at, turn=0.0, scale=1.0):
    """Construit une fois à l'origine, puis copie (les maillages sont partagés)."""
    if key not in _cache:
        objs = forge.made(fn)
        bpy.context.view_layer.update()
        _cache[key] = [(o, o.matrix_world.copy()) for o in objs]
        for o in objs:
            bpy.context.scene.collection.objects.unlink(o)
    from mathutils import Matrix
    mx = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Scale(scale, 4)
    for o, base in _cache[key]:
        c = o.copy()
        c.matrix_world = mx @ base
        bpy.context.scene.collection.objects.link(c)


def ground(height, color, size=260, n=150, paint=None):
    """Relief : height(x, y) ; paint(x, y, z) -> couleur d'une autre matière, ou None."""
    verts = [(x, y, height(x, y)) for j in range(n + 1) for i in range(n + 1)
             for x, y in [((i / n - 0.5) * size, (j / n - 0.5) * size)]]
    faces = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    ob = obj(verts, faces, mat(color, 0.98, grain=0.22), False)
    if paint:
        slots = {}
        for p in ob.data.polygons:
            c = p.center
            col = paint(c.x, c.y, c.z)
            if col:
                if col not in slots:
                    ob.data.materials.append(mat(col, 0.98, grain=0.22))
                    slots[col] = len(ob.data.materials) - 1
                p.material_index = slots[col]
    return ob


def noise(x, y, s=1.0):
    return (math.sin(x * 0.071 * s + 1.3) * math.cos(y * 0.053 * s - 0.7) + 0.5 * math.sin(x * 0.19 * s - y * 0.13 * s) + 0.25 * math.cos(x * 0.41 * s + y * 0.37 * s))


def near_path(x, y, pts, w):
    p = V(x, y, 0)
    for a, b in zip(pts, pts[1:]):
        a, b = V(a[0], a[1], 0), V(b[0], b[1], 0)
        t = max(0, min(1, (p - a).dot(b - a) / max((b - a).length_squared, 1e-6)))
        if (p - a.lerp(b, t)).length < w:
            return True
    return False


def water(z, color='2f6a82', size=600):
    obj([(-size, -size, z), (size, -size, z), (size, size, z), (-size, size, z)], [(0, 1, 2, 3)], mat(color, 0.08, grain=0), False)


def rock(at, r, color='6a6e72', seed=1, squash=(1, 1, 0.8), jag=0.28):
    rnd = random.Random(seed)
    ob = ball(at, (r * squash[0], r * squash[1], r * squash[2]), mat(color, 0.95, grain=0.3), 3 if r > 6 else 2, False)
    for v in ob.data.vertices:
        off = v.co - Vector(at)
        v.co = Vector(at) + off * (1 + rnd.uniform(-jag, jag))
    return ob


# Arbres -----------------------------------------------------------------

def pine(color, snow=None):
    tube((0, 0, 0), (0, 0, 2.0), 0.22, 0.18, mat('4a3424'))
    for k, (z, r) in enumerate(((1.4, 1.8), (2.6, 1.45), (3.7, 1.1), (4.7, 0.75))):
        rings([((0, 0, z), r, r), ((0, 0, z + 0.25), r * 0.75, r * 0.75), ((0, 0, z + 1.7), 0.02, 0.02)], mat(color, grain=0.3), 11, False, wave=0.14)
        if snow:
            rings([((0, 0, z + 1.05), r * 0.36, r * 0.36), ((0, 0, z + 1.72), 0.02, 0.02)], mat(snow), 11, False, wave=0.2)


def oak(color):
    tube((0, 0, 0), (0, 0, 2.3), 0.33, 0.22, mat('5a3e28'))
    rnd = random.Random(len(color) + int(color[:2], 16))
    for dx, dy, dz, r in ((0, 0, 3.4, 1.7), (1.2, 0.3, 2.9, 1.1), (-1.1, -0.4, 3.0, 1.2), (0.2, -1.0, 3.6, 1.0), (-0.3, 0.9, 3.9, 1.1)):
        rock((dx, dy, dz), r, color, rnd.randint(1, 99), (1, 1, 0.85), 0.16)


def birch(color):
    tube((0, 0, 0), (0.1, 0, 4.2), 0.14, 0.08, mat('dcd8cc'))
    for k in range(6):
        tube((0.02 * k - 0.01, 0, 0.5 + k * 0.55), (0.02 * k, 0, 0.6 + k * 0.55), 0.145 - k * 0.008, 0.145 - k * 0.008, mat('2a2a28'), caps=False)
    for k, (dx, dz, r) in enumerate(((0.1, 4.6, 0.9), (0.6, 3.8, 0.7), (-0.5, 3.6, 0.7))):
        rock((dx, 0, dz), r, color, k + 3, (1, 1, 1.15), 0.2)


def palm(color):
    pts = [(0, 0, 0), (0.25, 0, 1.6), (0.7, 0, 3.1), (1.3, 0, 4.3)]
    rings([(p, r, r) for p, r in zip(pts, (0.22, 0.18, 0.15, 0.13))], mat('7a5a38'), 9)
    top = V(1.3, 0, 4.35)
    for k in range(7):
        a = k * math.tau / 7
        d = V(math.cos(a), math.sin(a), 0)
        side = V(-d.y, d.x, 0)
        mid, end = top + d * 1.3 + V(0, 0, 0.3), top + d * 2.5 + V(0, 0, -0.6)
        slab([top, mid + side * 0.45, end, mid - side * 0.45], 0.03, mat(color))


def forest(rnd, n, area, kinds, height, avoid=lambda x, y: False, scale=(0.8, 1.3)):
    placed = 0
    for _ in range(n * 6):
        if placed >= n:
            break
        x, y = rnd.uniform(area[0], area[1]), rnd.uniform(area[2], area[3])
        if avoid(x, y):
            continue
        key, fn = kinds[rnd.randrange(len(kinds))]
        stamp(key, fn, (x, y, height(x, y) - 0.1), rnd.uniform(0, 6.3), rnd.uniform(*scale))
        placed += 1


# Bâtiments --------------------------------------------------------------

def roof(w, d, h, z, color, kind='gable', over=0.35):
    m = mat(color, 0.85, grain=0.28)
    a, b = w / 2 + over, d / 2 + over
    if kind == 'gable':
        obj([(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z), (-a, 0, z + h), (a, 0, z + h)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (0, 3, 2, 1)], m, False)
        tube((-a, 0, z + h), (a, 0, z + h), 0.1, 0.1, mat('3a2a1c'), 6)
    elif kind == 'hip':
        e = max(a - b * 0.9, 0.3)
        obj([(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z), (-e, 0, z + h), (e, 0, z + h)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (0, 3, 2, 1)], m, False)
    elif kind == 'steep':
        obj([(-a, -b, z - 0.5), (a, -b, z - 0.5), (a, b, z - 0.5), (-a, b, z - 0.5), (-a, 0, z + h * 1.5), (a, 0, z + h * 1.5)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (0, 3, 2, 1)], m, False)
        for sx in (-1, 1):
            tube((sx * a, -b, z - 0.5), (sx * a, b * 0.25, z + h * 1.9), 0.09, 0.06, mat('3a2a1c'), 6)
            tube((sx * a, b, z - 0.5), (sx * a, -b * 0.25, z + h * 1.9), 0.09, 0.06, mat('3a2a1c'), 6)
    elif kind == 'turf':
        rings([((0, 0, z - 0.25), a * 1.0, b * 1.0), ((0, 0, z + h * 0.6), a * 0.8, b * 0.55), ((0, 0, z + h), a * 0.55, b * 0.12)], mat(color, 1.0, grain=0.35), 16, True)
    elif kind == 'cone':
        rings([((0, 0, z), a * 1.1, b * 1.1), ((0, 0, z + h * 2.2), 0.02, 0.02)], m, 12, False)


def house(w, d, wall_h, style, roof_color, wall, frame='3a2618', roof_kind='gable', floors=1, lit=False):
    H = wall_h * floors
    if style == 'stilts':
        for x in (-w / 2 + 0.3, w / 2 - 0.3):
            for y in (-d / 2 + 0.3, d / 2 - 0.3):
                tube((x, y, -0.8), (x, y, 1.0), 0.14, 0.14, mat(frame), 8)
        box((0, -0.5, 1.0), (w / 2 + 0.3, d / 2 + 0.8, 0.09), mat('7a5a3a'), 0.02)
        for k in range(4):
            box((w * 0.3, -d / 2 - 1.35 - k * 0.3, 0.85 - k * 0.25), (0.5, 0.16, 0.05), mat('7a5a3a'), 0.01)
    base = 1.05 if style == 'stilts' else 0.0
    if style == 'log':
        for k in range(int(H / 0.34)):
            z = base + 0.17 + k * 0.34
            for y in (-d / 2, d / 2):
                tube((-w / 2 - 0.25, y, z), (w / 2 + 0.25, y, z), 0.18, 0.18, mat(wall, grain=0.3), 8, False)
            for x in (-w / 2, w / 2):
                tube((x, -d / 2 - 0.25, z + 0.15), (x, d / 2 + 0.25, z + 0.15), 0.18, 0.18, mat(wall, grain=0.3), 8, False)
    else:
        box((0, 0, base + H / 2), (w / 2, d / 2, H / 2), mat(wall, 0.95, grain=0.22), 0.03)
    if style == 'timber':
        for f in range(floors):
            z0 = f * wall_h
            for y in (-d / 2 - 0.03, d / 2 + 0.03):
                for z in (z0 + 0.1, z0 + wall_h - 0.08):
                    box((0, y, z), (w / 2 + 0.05, 0.06, 0.09), mat(frame), 0.01)
                n = max(2, int(w / 1.5))
                for i in range(n + 1):
                    x = -w / 2 + i * w / n
                    box((x, y, z0 + wall_h / 2), (0.08, 0.06, wall_h / 2), mat(frame), 0.01)
                    if i < n and i % 2 == 0:
                        tube((x + 0.1, y, z0 + 0.15), (x + w / n - 0.1, y, z0 + wall_h - 0.15), 0.055, 0.055, mat(frame), 6, False)
    if style == 'stone':
        rnd = random.Random(int(w * 10))
        for x in (-w / 2, w / 2):
            for y in (-d / 2, d / 2):
                for k in range(int(H / 0.4)):
                    box((x, y, 0.2 + k * 0.4), (0.22 + (k % 2) * 0.1, 0.22 + (1 - k % 2) * 0.1, 0.17), mat('8a8a86', grain=0.25), 0.04)
        for _ in range(int(w * H * 2)):
            box((rnd.uniform(-w / 2 + 0.3, w / 2 - 0.3), -d / 2 - 0.01, rnd.uniform(0.2, H - 0.2)), (0.22, 0.04, 0.12), mat('9a9890' if rnd.random() < 0.5 else '7c7a74'), 0.02)
    # porte et fenêtres
    box((-w * 0.18, -d / 2 - 0.05, base + 0.85), (0.45, 0.06, 0.85), mat('4a2c18'), 0.02)
    box((-w * 0.18 + 0.28, -d / 2 - 0.13, base + 0.85), (0.04, 0.03, 0.04), mat('c8a040', 0.4, 0.8), 0.01)
    glass = mat('ffc870', 0.3, glow=3.5) if lit else mat('2a3c52', 0.15)
    for f in range(floors):
        for x in ([w * 0.24] if f == 0 else [-w * 0.26, w * 0.24]):
            z = base + f * wall_h + 1.35
            box((x, -d / 2 - 0.05, z), (0.36, 0.04, 0.34), glass, 0.01)
            for dx, dz, hx, hz in ((0, 0.38, 0.45, 0.05), (0, -0.38, 0.45, 0.06), (-0.4, 0, 0.05, 0.38), (0.4, 0, 0.05, 0.38), (0, 0, 0.025, 0.34), (0, 0, 0.36, 0.025)):
                box((x + dx, -d / 2 - 0.1, z + dz), (hx, 0.035, hz), mat(frame), 0.008)
    rh = min(w, d) * 0.45
    roof(w, d, rh, base + H, roof_color, roof_kind)
    if roof_kind != 'cone':
        box((w * 0.28, d * 0.12, base + H + rh * 0.75), (0.24, 0.24, rh * 0.55), mat('7a6a60', grain=0.3), 0.04)


def stamp_house(at, turn, **k):
    k.setdefault('w', 4.6)
    k.setdefault('d', 3.8)
    k.setdefault('wall_h', 2.4)
    stamp(('house', tuple(sorted(k.items()))), lambda: house(**k), at, turn)


def tower(at, r, h, wall, roof_color, top='cone', banner=None):
    x, y, z = at
    rings([((x, y, z), r * 1.12, r * 1.12), ((x, y, z + 0.6), r, r), ((x, y, z + h), r, r)], mat(wall, grain=0.3), 14, False)
    if top == 'cone':
        rings([((x, y, z + h), r * 1.3, r * 1.3), ((x, y, z + h + r * 2.6), 0.02, 0.02)], mat(roof_color, grain=0.3), 14, False)
        tube((x, y, z + h + r * 2.4), (x, y, z + h + r * 3.3), 0.05, 0.03, mat('2a2a2a'), 6)
        slab([(x, y, z + h + r * 3.25), (x + 1.0, y, z + h + r * 3.1), (x, y, z + h + r * 2.9)], 0.04, mat(banner or roof_color))
    else:
        rings([((x, y, z + h), r * 1.18, r * 1.18), ((x, y, z + h + 0.5), r * 1.18, r * 1.18)], mat(wall), 14, False)
        for k in range(8):
            a = k * math.tau / 8
            box((x + math.cos(a) * r * 1.05, y + math.sin(a) * r * 1.05, z + h + 0.85), (0.25, 0.25, 0.38), mat(wall), 0.04)
    for k in range(3):
        box((x, y - r - 0.01, z + h * 0.3 + k * h * 0.25), (0.12, 0.06, 0.35), mat('1a1a20'), 0.01)
    if banner:
        slab([(x - 0.5, y - r - 0.12, z + h - 0.3), (x + 0.5, y - r - 0.12, z + h - 0.3), (x + 0.5, y - r - 0.12, z + h - 2.6), (x, y - r - 0.12, z + h - 2.1), (x - 0.5, y - r - 0.12, z + h - 2.6)], 0.05, mat(banner))


def wall_line(a, b, h, wall, z=0.0, stakes=False):
    a, b = V(a[0], a[1], 0), V(b[0], b[1], 0)
    d = b - a
    turn = math.atan2(d.y, d.x)
    if stakes:
        n = int(d.length / 0.42)
        for i in range(n + 1):
            p = a.lerp(b, i / max(n, 1))
            hh = h * (0.9 + 0.12 * math.sin(i * 2.3))
            tube((p.x, p.y, z - 0.2), (p.x, p.y, z + hh), 0.2, 0.19, mat(wall, grain=0.3), 7, False)
            cone((p.x, p.y, z + hh), (p.x, p.y, z + hh + 0.45), 0.19, mat(wall), 7, smooth=False)
        return
    mid = (a + b) / 2
    box((mid.x, mid.y, z + h / 2), (d.length / 2, 0.55, h / 2), mat(wall, grain=0.3), 0.05, (0, 0, turn))
    n = int(d.length / 1.2)
    for i in range(n + 1):
        p = a.lerp(b, i / max(n, 1))
        box((p.x, p.y, z + h + 0.3), (0.34, 0.58, 0.32), mat(wall, grain=0.3), 0.05, (0, 0, turn))


def church(at, turn, wall, roof_color, spire=True, frame='3a2618', lit=False):
    def make():
        house(5.0, 8.0, 4.0, 'stone', roof_color, wall, frame, 'gable', 1, lit)
        box((0, -5.0, 4.0), (1.4, 1.4, 4.0), mat(wall, grain=0.25), 0.05)
        rings([((0, -5.0, 8.0), 2.0, 2.0), ((0, -5.0, 8.0 + (6.0 if spire else 2.2)), 0.02, 0.02)], mat(roof_color), 4, False)
        box((0, -6.45, 1.2), (0.6, 0.06, 1.2), mat('4a2c18'), 0.02)
        ball((0, -6.45, 5.6), (0.55, 0.08, 0.55), mat('e8b040', 0.2, glow=1.5 if lit else 0.3))
    stamp(('church', wall, roof_color, spire, lit), make, at, turn)


def well(at, roof_color='7a3a2a'):
    x, y, z = at
    rings([((x, y, z), 0.9, 0.9), ((x, y, z + 0.8), 0.9, 0.9)], mat('8a8a86', grain=0.3), 12, False)
    rings([((x, y, z + 0.8), 0.7, 0.7), ((x, y, z + 0.82), 0.7, 0.7)], mat('10202a', 0.1), 12, False)
    for sx in (-0.85, 0.85):
        tube((x + sx, y, z), (x + sx, y, z + 2.3), 0.08, 0.08, mat('5a3e28'), 7)
    rings([((x, y, z + 2.2), 1.4, 1.1), ((x, y, z + 3.1), 0.02, 0.02)], mat(roof_color), 4, False)


def stall(at, turn, cloth, seed=1):
    def make():
        for x in (-1.1, 1.1):
            for y, h in ((-0.6, 1.9), (0.6, 2.4)):
                tube((x, y, 0), (x, y, h), 0.06, 0.06, mat('6e4a2b'), 6)
        box((0, -0.55, 0.9), (1.2, 0.35, 0.08), mat('8a6a42'), 0.02)
        for k in range(6):
            slab([(-1.35 + k * 0.45, -0.85, 1.85), (-0.9 + k * 0.45, -0.85, 1.85), (-0.9 + k * 0.45, 0.75, 2.5), (-1.35 + k * 0.45, 0.75, 2.5)], 0.04, mat(cloth if k % 2 == 0 else 'e8e0cc'))
        rnd = random.Random(seed)
        for _ in range(26):
            ball((rnd.uniform(-1, 1), rnd.uniform(-0.75, -0.35), 1.08), 0.11, mat(rnd.choice(('c23a2a', 'd8a030', '5a8a3a', '8a5a2a'))), 2)
    stamp(('stall', cloth, seed), make, at, turn)


def person(at, color, turn=0.0):
    def make():
        for sx in (-0.13, 0.13):
            tube((sx, 0, 0), (sx, 0, 0.7), 0.09, 0.1, mat('3a3028'), 7)
        rings([((0, 0, 0.65), 0.3, 0.22), ((0, 0, 1.0), 0.24, 0.18), ((0, 0, 1.4), 0.3, 0.19), ((0, 0, 1.52), 0.12, 0.1)], mat(color), 10)
        ball((0, 0, 1.7), 0.17, mat('d8a07c'), 2)
    stamp(('person', color), make, at, turn)


def lamp(at, color='ffb040', power=60):
    x, y, z = at
    tube((x, y, z), (x, y, z + 2.2), 0.07, 0.06, mat('3a2a1c'), 7)
    ball((x, y, z + 2.35), 0.17, mat(color, 0.3, glow=8.0))
    if power:
        forge.point((x, y - 0.25, z + 2.35), power, color, 0.2)


def fence(pts, z, color='7a5a3a'):
    for a, b in zip(pts, pts[1:]):
        a, b = V(a[0], a[1], 0), V(b[0], b[1], 0)
        n = max(1, int((b - a).length / 1.6))
        for i in range(n + 1):
            p = a.lerp(b, i / n)
            tube((p.x, p.y, z(p.x, p.y) if callable(z) else z), (p.x, p.y, (z(p.x, p.y) if callable(z) else z) + 1.0), 0.07, 0.06, mat(color), 6)
        for h in (0.55, 0.9):
            za, zb = (z(a.x, a.y), z(b.x, b.y)) if callable(z) else (z, z)
            tube((a.x, a.y, za + h), (b.x, b.y, zb + h), 0.045, 0.045, mat(color), 6, False)


def boat(at, turn, hull='6e4a2b', sail=None, scale=1.0):
    def make():
        rings([((-2.6, 0, 0.75), 0.05, 0.05), ((-1.8, 0, 0.35), 0.55, 0.38), ((0, 0, 0.25), 0.9, 0.45), ((1.8, 0, 0.35), 0.55, 0.38), ((2.6, 0, 0.75), 0.05, 0.05)], mat(hull, grain=0.3), 10, False)
        box((0, 0, 0.62), (1.7, 0.66, 0.05), mat('3a2a1c'), 0.02)
        if sail:
            tube((0, 0, 0.5), (0, 0, 4.6), 0.1, 0.07, mat('5a3e28'), 7)
            tube((-1.5, 0, 4.2), (1.5, 0, 4.2), 0.06, 0.06, mat('5a3e28'), 6)
            for k in range(5):
                x = -1.35 + k * 0.54
                slab([(x, -0.1, 4.15), (x + 0.54, -0.1, 4.15), (x + 0.6, -0.35, 1.6), (x - 0.06, -0.35, 1.6)], 0.03, mat(sail if k % 2 == 0 else 'e8e0cc'))
    stamp(('boat', hull, sail), make, at, turn, scale)


def fire(at, color='ff7a10', power=300, big=1.0):
    x, y, z = at
    for k in range(7):
        a = k * 0.9
        rock((x + math.cos(a) * 0.55 * big, y + math.sin(a) * 0.55 * big, z + 0.1), 0.18 * big, '55555a', k)
    for k, (c, r, h) in enumerate(((color, 0.38, 1.1), ('ffb830', 0.26, 0.85), ('fff0a0', 0.13, 0.55))):
        cone((x, y - 0.03 * k, z), (x + 0.08 * k, y, z + h * big), r * big, mat(c, 0.5, glow=4.0 + k * 2), 9)
    forge.point((x, y, z + 0.9 * big), power, color, 0.4)


def crystal(at, h, color, glow=2.5, seed=1):
    rnd = random.Random(seed)
    for k in range(5):
        p = Vector(at) + V(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 0) * h * 0.6
        d = V(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 1).normalized()
        L = h * rnd.uniform(0.5, 1.0) * (1.3 if k == 0 else 0.8)
        rings([(p, L * 0.13, L * 0.13), (p + d * L * 0.75, L * 0.11, L * 0.11), (p + d * L, 0.01, 0.01)], mat(color, 0.15, glow=glow), 6, False)


def sky(mood):
    """Ambiances reprises du style A."""
    if mood == 'jour':
        forge.world('a8c8d4', 0.65)
        forge.sun((-0.45, -0.6, 0.65), 3.2, 'fff0d8', 3)
    elif mood == 'soir':
        forge.world('a8a0c0', 1.1)
        forge.sun((-0.7, -0.5, 0.45), 4.2, 'ffc088', 4)
    elif mood == 'brume':
        forge.world('c2d6da', 0.85)
        forge.sun((-0.3, -0.5, 0.7), 1.4, 'e8f0f0', 25)
    elif mood == 'nuit':
        forge.world('35608c', 2.6)
        forge.sun((-0.4, -0.55, 0.6), 4.0, 'b8d0f4', 3)
    elif mood == 'grotte':
        forge.world('101820', 0.35)


def shot(path, cam, target, lens=32, samples=20):
    forge.render(path, cam, target, (900, 560), lens, samples)
