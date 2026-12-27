"""Propositions des boss et des bêtes.
python beasts.py <dossier> [--only=wolf,troll] [--samples=20]"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import forge, people, props
from mathutils import Vector
from forge import mat, ball, box, tube, cone, rings, slab

V = lambda *a: Vector(a)
BONE, IRON = 'e3d9c2', '5d646c'


def eyes(at, gap, r, color, glow=0.0):
    for sx in (-1, 1):
        ball(V(sx * gap, at[1], at[2]) + V(at[0], 0, 0), r, mat(color, 0.15, glow=glow, grain=0))


def crystals(c, n, spread, length, color, glow=2.0, seed=5, up=1.0):
    rnd = random.Random(seed)
    for _ in range(n):
        p = Vector(c) + V(rnd.uniform(-spread, spread), rnd.uniform(-spread * 0.7, spread * 0.7), rnd.uniform(-0.05, 0.05))
        d = V(rnd.uniform(-0.5, 0.5), rnd.uniform(-0.1, 0.7), rnd.uniform(0.5, 1.0) * up).normalized()
        L = length * rnd.uniform(0.6, 1.4)
        cone(p, p + d * L, L * 0.17, mat(color, 0.15, glow=glow), 5, smooth=False)


def rocks(c, r, color, seed=2, squash=(1, 1, 1), jag=0.22):
    rnd = random.Random(seed)
    ob = ball(c, (r * squash[0], r * squash[1], r * squash[2]), mat(color, 0.95, grain=0.3), 2, False)
    for v in ob.data.vertices:
        off = v.co - Vector(c)
        v.co = Vector(c) + off * (1 + rnd.uniform(-jag, jag))
    return ob


def quad(o):
    """Quadrupède, de trois quarts : museau vers -y. Cotes en mètres."""
    L, H, G = o.get('len', 1.0), o.get('height', 0.8), o.get('girth', 0.22)
    coat, belly = mat(o['coat'], 0.95, grain=o.get('grain', 0.28)), mat(o.get('belly', o['coat']), 0.95)
    dark = mat(o.get('dark', '2c241e'), 0.8)
    leg = H - G * 0.7
    zc = leg + G * 0.55
    chest, rump = V(0, -L * 0.34, zc + o.get('hump', 0.0)), V(0, L * 0.34, zc - o.get('slope', 0.0))
    rings([(rump + V(0, G * 0.9, 0), G * 0.35, G * 0.4), (rump, G * 0.95 * o.get('rump', 1.0), G * 1.02), (V(0, 0, zc - G * 0.04), G * 0.85, G * o.get('mid', 0.92)),
           (chest, G * o.get('chest', 1.08), G * 1.16), (chest + V(0, -G * 0.85, G * 0.1), G * 0.55, G * 0.65)], coat, 18)
    ball(chest + V(0, 0.02, -G * 0.45), (G * 0.8, G * 1.0, G * 0.66), belly)
    lr = G * o.get('leg_r', 0.34)
    for sx in (-1, 1):
        for front, p in ((True, chest), (False, rump)):
            x = sx * G * 0.68
            top = V(x, p.y, p.z - G * 0.25)
            mid = V(x, p.y + (-0.01 if front else H * 0.13), leg * 0.52)
            low = V(x, p.y + (-0.03 if front else H * 0.04), leg * 0.14)
            foot = V(x, low.y - lr * 0.9, lr * 0.55)
            ball(top, (lr * 1.35, lr * 1.8, lr * 2.0), coat)
            tube(top, mid, lr * 1.25, lr * 0.75, coat)
            tube(mid, low, lr * 0.75, lr * 0.55, mat(o.get('sock', o['coat']), 0.95))
            tube(low, V(x, low.y - lr * 0.3, lr * 0.7), lr * 0.55, lr * 0.55, mat(o.get('sock', o['coat']), 0.95))
            ball(foot + V(0, 0.01, 0), (lr * 0.85, lr * 1.15, lr * 0.62), dark if o.get('hoof') else mat(o.get('sock', o['coat'])))
            if o.get('claws'):
                for k in (-1, 0, 1):
                    cone(foot + V(k * lr * 0.4, -lr * 0.9, 0), foot + V(k * lr * 0.45, -lr * 1.7, -lr * 0.3), lr * 0.17, mat(BONE), 5)
    nk = o.get('neck', 0.3)
    base = chest + V(0, -G * 0.5, G * 0.4)
    head = base + V(0, -nk * o.get('neck_fwd', 0.65), nk * o.get('neck_up', 0.75))
    nr = o.get('neck_r', 0.55) * G
    rings([(base + V(0, G * 0.3, -G * 0.2), nr * 1.5, nr * 1.6), (base.lerp(head, 0.55), nr * 1.05, nr * 1.15), (head, nr * 0.85, nr * 0.9)], coat, 14)
    h = o.get('head', 0.16)
    ball(head, (h * 0.85, h * 0.95, h * 0.85), coat)
    sl, sr, sd = o.get('snout', 0.16), o.get('snout_r', 0.07), o.get('snout_drop', 0.05)
    tip = head + V(0, -h * 0.7 - sl, -sd)
    rings([(head + V(0, -h * 0.4, -h * 0.1), sr * 1.5, sr * 1.4), (tip, sr, sr * 0.9), (tip + V(0, -sr * 0.4, 0), sr * 0.5, sr * 0.45)], mat(o.get('muzzle', o['coat']), 0.9), 14)
    ball(tip + V(0, -sr * 0.55, sr * 0.3), (sr * 0.5, sr * 0.35, sr * 0.4), dark)
    eyes((0, head.y - h * 0.72, head.z + h * 0.25), h * 0.48, h * 0.13, o.get('eyes', '14100c'), o.get('eye_glow', 0.0))
    ear, ew = o.get('ear', 0.1), o.get('ear_w', 0.05)
    for sx in (-1, 1):
        a = head + V(sx * h * 0.55, h * 0.15, h * 0.55)
        tip_e = a + V(sx * ear * o.get('ear_out', 0.35), ear * o.get('ear_back', 0.1), ear)
        rings([(a, ew, ew * 0.6), (a.lerp(tip_e, 0.5), ew * 0.95, ew * 0.45), (tip_e, ew * o.get('ear_tip', 0.08), ew * 0.08)], mat(o.get('ear_c', o['coat'])), 10)
    tail = o.get('tail')
    if tail:
        a = rump + V(0, G * 0.95, G * 0.2)
        kind, tl = tail[0], tail[1]
        tc = mat(tail[2] if len(tail) > 2 else o['coat'], 0.95, grain=0.3)
        if kind == 'bush':
            rings([(a, G * 0.14, G * 0.14), (a + V(0, tl * 0.45, 0.02), G * 0.42, G * 0.42), (a + V(0, tl * 0.85, -0.02), G * 0.28, G * 0.28), (a + V(0, tl * 1.05, -0.03), 0.01, 0.01)], tc, 14)
            if o.get('tail_tip'):
                ball(a + V(0, tl * 0.9, -0.022), (G * 0.25, G * 0.4, G * 0.25), mat(o['tail_tip']))
        elif kind == 'puff':
            ball(a, tl, tc)
        elif kind == 'hair':
            rings([(a, G * 0.2, G * 0.2), (a + V(0, tl * 0.3, -tl * 0.25), G * 0.34, G * 0.28), (a + V(0, tl * 0.38, -tl), 0.01, 0.01)], tc, 12)
        else:
            tube(a, a + V(0, tl, -tl * 0.4), G * 0.1, G * 0.04, tc)
    mane = o.get('mane')
    if mane:
        m = mat(mane[0], 0.9, grain=0.3)
        rnd = random.Random(4)
        for k in range(34):
            f = k / 33
            p = head.lerp(base, f) + V(0, nr * 0.55, nr * (0.75 + 0.3 * f))
            cone(p + V(rnd.uniform(-0.02, 0.02), 0, -0.03), p + V(rnd.uniform(-0.05, 0.05), mane[1] * 0.6, mane[1] * rnd.uniform(0.2, 1.0)), nr * 0.28, m, 5)
    ridge = o.get('ridge')
    if ridge:
        for k in range(14):
            f = k / 13
            p = chest.lerp(rump, f) + V(0, 0, G * (1.02 - 0.15 * f))
            cone(p, p + V(0, ridge[1] * 0.6, ridge[1] * (1 - f * 0.5)), ridge[1] * 0.22, mat(ridge[0]), 6)
    if o.get('ruff'):
        rnd = random.Random(8)
        m = mat(o['ruff'], 0.95, grain=0.3)
        for k in range(110):
            f, a = rnd.random(), rnd.uniform(0, math.tau)
            c = head.lerp(base, 0.35 + f * 0.65)
            d = V(math.cos(a), 0.0, math.sin(a))
            p = c + d * nr * (1.0 + f * 0.4)
            cone(p - d * 0.03, p + d * nr * 0.45 + V(0, nr * 0.8, -nr * 0.2), nr * 0.2, m, 5)
    if o.get('antlers'):
        kind, size, col = o['antlers']
        m = mat(col, 0.5, glow=2.5 if col[0] == '9' else 0.0)
        for sx in (-1, 1):
            a = head + V(sx * h * 0.4, h * 0.1, h * 0.75)
            b = a + V(sx * size * 0.35, size * 0.15, size * 0.45)
            c = b + V(sx * size * 0.25, size * 0.05, size * 0.5)
            tube(a, b, size * 0.045, size * 0.035, m, 8)
            tube(b, c, size * 0.035, size * 0.012, m, 8)
            for p, q in ((a.lerp(b, 0.5), V(0, -size * 0.3, size * 0.2)), (b, V(sx * size * 0.05, -size * 0.25, size * 0.3)), (b.lerp(c, 0.55), V(-sx * size * 0.12, size * 0.1, size * 0.3))):
                tube(p, p + q, size * 0.028, size * 0.008, m, 8)
            if kind == 'palm':
                slab([a.lerp(b, 0.7), b + V(sx * size * 0.45, 0, size * 0.15), c + V(sx * size * 0.2, 0, -size * 0.05), c, b], 0.04, m)
    if o.get('tusks'):
        for sx in (-1, 1):
            a = tip + V(sx * sr * 0.8, sr * 0.6, -sr * 0.2)
            rings([(a, sr * 0.24, sr * 0.24), (a + V(sx * o['tusks'] * 0.5, -o['tusks'] * 0.35, o['tusks'] * 0.25), sr * 0.18, sr * 0.18),
                   (a + V(sx * o['tusks'] * 0.45, -o['tusks'] * 0.25, o['tusks'] * 0.95), 0.003, 0.003)], mat(BONE, 0.4), 8)
    if o.get('fangs'):
        for sx in (-1, 1):
            a = tip + V(sx * sr * 0.55, sr * 0.3, -sr * 0.5)
            cone(a, a + V(0, 0, -o['fangs']), o['fangs'] * 0.22, mat(BONE), 6)
    if o.get('spots'):
        rnd = random.Random(1)
        for _ in range(40):
            f, a = rnd.random(), rnd.uniform(0.25, 1.35)
            sx = rnd.choice((-1, 1))
            p = chest.lerp(rump, f) + V(sx * math.sin(a) * G * 0.93, 0, math.cos(a) * G * 0.98)
            ball(p, G * 0.07, mat(o['spots']), 2)
    if o.get('crystals'):
        crystals(chest.lerp(rump, 0.35) + V(0, 0, G * 0.9), 14, G * 0.5, G * 0.8, o['crystals'])
    if o.get('barding'):
        col, trim = o['barding']
        rings([(V(0, rump.y + G * 0.5, zc), G * 1.02, G * 1.1), (V(0, 0, zc), G * 0.94, G * 1.0), (V(0, chest.y - G * 0.4, zc), G * 1.18, G * 1.22)], mat(col), 18)
        for y in (chest.y - G * 0.4, rump.y + G * 0.5):
            rings([(V(0, y - 0.02, zc), G * 1.2, G * 1.24), (V(0, y + 0.02, zc), G * 1.2, G * 1.24)], mat(trim, 0.4, 0.8), 18)
        box(head + V(0, -h * 0.85, h * 0.25), (h * 0.35, h * 0.1, h * 0.65), mat(trim, 0.4, 0.8), 0.02, (-0.35, 0, 0))
    if o.get('saddle'):
        s = o['saddle']
        ball(V(0, 0, zc + G * 0.88), (G * 0.72, G * 0.95, G * 0.24), mat(s, 0.6))
        for y in (-G * 0.75, G * 0.75):
            ball(V(0, y, zc + G * 1.05), (G * 0.34, G * 0.16, G * 0.24), mat(s, 0.6))
        rings([(V(0, -0.02, zc), G * 0.9, G * 0.99), (V(0, 0.02, zc), G * 0.9, G * 0.99)], mat('2c1c10'), 18)
        for sx in (-1, 1):
            tube(V(sx * G * 0.95, 0, zc + G * 0.3), V(sx * G * 1.02, -0.04, zc - G * 0.75), 0.012, 0.012, mat('2c1c10'), 6)
            rings([(V(sx * G * 1.02, -0.04, zc - G * 0.85), 0.05, 0.02), (V(sx * G * 1.02, -0.04, zc - G * 0.77), 0.05, 0.02)], mat(IRON, 0.4, 0.8), 10)
        if o.get('bags'):
            for sx in (-1, 1):
                box(V(sx * G * 1.05, rump.y - G * 0.3, zc), (G * 0.22, G * 0.45, G * 0.42), mat(o['bags']), 0.05)


def bat(o):
    c = V(0, 0, 1.15)
    fur, skin = mat(o['coat'], 0.95, grain=0.3), mat(o['wing'], 0.8)
    ball(c, (0.2, 0.19, 0.27), fur)
    head = c + V(0, -0.08, 0.32)
    ball(head, 0.16 * o.get('head', 1.0), fur)
    eyes((0, head.y - 0.14, head.z + 0.04), 0.065, 0.028, o['eyes'], 3.0)
    ball(head + V(0, -0.15, -0.03), (0.06, 0.05, 0.05), mat(o.get('nose', '6a3a3a')))
    for sx in (-1, 1):
        cone(head + V(sx * 0.08, 0, 0.1), head + V(sx * o.get('ear', 0.17), 0.02, 0.1 + o.get('ear', 0.17) * 1.6), 0.065, fur)
        cone(head + V(sx * 0.035, -0.14, -0.06), head + V(sx * 0.035, -0.15, -0.15), 0.014, mat(BONE), 6)
        S = o.get('span', 1.1)
        root, elbow, wrist = c + V(sx * 0.16, 0, 0.12), c + V(sx * S * 0.45, 0.06, 0.42), c + V(sx * S * 0.75, 0.04, 0.55)
        tips = [c + V(sx * S * 1.15, 0.0, 0.36), c + V(sx * S * 0.98, 0.05, -0.08), c + V(sx * S * 0.62, 0.06, -0.24)]
        slab([root, elbow, wrist, tips[0], c + V(sx * S * 0.86, 0.05, 0.22), tips[1], c + V(sx * S * 0.6, 0.06, 0.06), tips[2], c + V(sx * S * 0.34, 0.06, -0.02), c + V(sx * 0.14, 0, -0.14)], 0.012, skin)
        for a, b in ((root, elbow), (elbow, wrist)):
            tube(a, b, 0.035, 0.028, fur, 8)
        for t in tips:
            tube(wrist, t, 0.022, 0.006, fur, 6)
        cone(wrist, wrist + V(sx * 0.04, -0.03, 0.12), 0.02, mat(BONE), 6)
        tube(c + V(sx * 0.09, 0, -0.2), c + V(sx * 0.11, -0.04, -0.42), 0.03, 0.018, fur, 6)
    if o.get('ruff'):
        for k in range(24):
            a = k * math.tau / 24
            p = c + V(math.cos(a) * 0.17, math.sin(a) * 0.16, 0.17)
            cone(p, p + V(math.cos(a) * 0.08, math.sin(a) * 0.08, -0.1), 0.035, mat(o['ruff']), 5)
    if o.get('crystals'):
        crystals(c + V(0, 0.12, 0.2), 10, 0.14, 0.22, o['crystals'])


def spider(o):
    s = o.get('size', 1.0)
    body, leg_m = mat(o['coat'], 0.7, grain=0.3), mat(o['leg'], 0.7)
    zc = 0.45 * s * o.get('tall', 1.0)
    ab = V(0, 0.32 * s, zc + 0.08 * s)
    ball(ab, (0.34 * s, 0.42 * s, 0.32 * s), body, 4)
    head = V(0, -0.2 * s, zc)
    ball(head, (0.23 * s, 0.25 * s, 0.18 * s), body)
    for k, (x, z, r) in enumerate(((0.06, 0.07, 0.042), (0.14, 0.05, 0.028), (0.04, 0.13, 0.022), (0.12, 0.12, 0.018))):
        eyes((0, head.y - 0.23 * s + k * 0.012 * s, head.z + z * s), x * s, r * s, o['eyes'], 3.0)
    for sx in (-1, 1):
        a = head + V(sx * 0.08 * s, -0.22 * s, -0.05 * s)
        tube(a, a + V(0, -0.07 * s, -0.1 * s), 0.045 * s, 0.03 * s, leg_m, 8)
        cone(a + V(0, -0.07 * s, -0.1 * s), a + V(-sx * 0.03 * s, -0.08 * s, -0.24 * s), 0.026 * s, mat(o.get('fang', BONE), 0.3), 6)
        for k in range(4):
            ang = -0.85 + k * 0.55
            root = V(sx * 0.17 * s, -0.16 * s + k * 0.09 * s, zc)
            dirv = V(sx * math.cos(ang), math.sin(ang), 0)
            knee = root + dirv * 0.45 * s + V(0, 0, 0.38 * s * o.get('tall', 1.0))
            ankle = root + dirv * 0.82 * s + V(0, 0, 0.02 * s)
            foot = root + dirv * 0.95 * s
            foot.z = 0.0
            tube(root, knee, 0.055 * s, 0.04 * s, leg_m, 8)
            tube(knee, ankle, 0.04 * s, 0.028 * s, leg_m, 8)
            cone(ankle, foot, 0.028 * s, mat(o.get('tip', o['leg'])), 8)
            ball(knee, 0.052 * s, mat(o.get('joint', o['leg'])), 2)
    if o.get('mark'):
        for k, r in enumerate((0.1, 0.075, 0.055)):
            ball(ab + V(0, -0.18 * s + k * 0.19 * s, 0.29 * s - k * 0.02 * s), (r * s, r * s * 1.2, 0.035 * s), mat(o['mark'], glow=o.get('mark_glow', 0.0)), 2)
    if o.get('hairs'):
        rnd = random.Random(2)
        for _ in range(220):
            d = V(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.2, 1)).normalized()
            p = ab + V(d.x * 0.33 * s, d.y * 0.41 * s, d.z * 0.31 * s)
            cone(p, p + d * 0.09 * s + V(0, 0.04 * s, 0), 0.012 * s, mat(o['hairs']), 4)
    if o.get('eggs'):
        rnd = random.Random(6)
        for _ in range(26):
            ball(ab + V(rnd.uniform(-0.22, 0.22) * s, rnd.uniform(-0.1, 0.34) * s, rnd.uniform(0.2, 0.34) * s), rnd.uniform(0.04, 0.075) * s, mat(o['eggs'], 0.25, glow=0.5), 2)
    if o.get('crystals'):
        crystals(ab + V(0, 0, 0.26 * s), 14, 0.2 * s, 0.26 * s, o['crystals'])
    if o.get('plates'):
        for k in range(4):
            y = -0.2 + k * 0.18
            ball(ab + V(0, y * s, (0.27 - abs(y) * 0.2) * s), (0.27 * s, 0.11 * s, 0.09 * s), mat(o['plates'], 0.35, 0.3), 2, False)


def golem(o):
    rock, core = o['rock'], o['core']
    lava = mat(core, 0.4, glow=4.0)
    w = o.get('wide', 1.0)
    for sx in (-1, 1):
        rocks(V(sx * 0.42 * w, 0, 0.35), 0.3, rock, 3 + sx, (0.95, 1, 1.25))
        rocks(V(sx * 0.45 * w, -0.1, 0.1), 0.26, rock, 9 + sx, (1.1, 1.4, 0.55))
        ball(V(sx * 0.4 * w, 0, 0.72), 0.14, lava, 2)
        sh = V(sx * 0.95 * w, 0, 2.05)
        rocks(sh, 0.42 * o.get('shoulder', 1.0), rock, 11 + sx)
        ball(sh + V(sx * 0.08, 0, -0.42), 0.17, lava, 2)
        rocks(sh + V(sx * 0.2, -0.05, -0.72), 0.28, rock, 13 + sx, (0.9, 0.9, 1.2))
        ball(sh + V(sx * 0.22, -0.1, -1.08), 0.14, lava, 2)
        rocks(sh + V(sx * 0.24, -0.16, -1.45), 0.4 * o.get('fist', 1.0), rock, 17 + sx, (1, 1, 0.95))
    ball(V(0, 0, 1.0), (0.34, 0.3, 0.3), lava, 2)
    rocks(V(0, 0, 0.92), 0.34, rock, 21, (1.3, 1.0, 0.6))
    ball(V(0, 0.02, 1.62), (0.55 * w, 0.4, 0.5), lava, 2)
    for k, (x, y, z, r) in enumerate(((-0.34, -0.3, 1.82, 0.33), (0.34, -0.3, 1.82, 0.33), (0, -0.33, 1.38, 0.28), (0, 0.24, 1.8, 0.56), (-0.45, 0, 1.45, 0.25), (0.45, 0, 1.45, 0.25))):
        rocks(V(x * w, y, z), r, rock, 30 + k, (1, 0.85, 0.95), 0.18)
    head = V(0, -0.22, 2.42)
    rocks(head, 0.27 * o.get('head', 1.0), rock, 41, (1.05, 0.95, 0.9), 0.14)
    eyes((0, head.y - 0.29 * o.get('head', 1.0), head.z + 0.02), 0.1, 0.045, o.get('eyes', 'ffe060'), 6.0)
    if o.get('spikes'):
        crystals(V(0, 0.2, 2.35), 18, 0.55, 0.6, o['spikes'], 2.5)
    if o.get('horns'):
        for sx in (-1, 1):
            rings([(head + V(sx * 0.2, 0, 0.1), 0.1, 0.1), (head + V(sx * 0.55, 0, 0.3), 0.07, 0.07), (head + V(sx * 0.55, -0.15, 0.7), 0.004, 0.004)], mat(o['horns'], 0.5), 8)
    if o.get('moss'):
        rnd = random.Random(12)
        for _ in range(70):
            ball(V(rnd.uniform(-1.1, 1.1) * w, rnd.uniform(-0.25, 0.35), rnd.uniform(2.1, 2.45)), rnd.uniform(0.05, 0.13), mat(o['moss'], 1.0), 2, False)


def dragon(o):
    coat, belly, mem = mat(o['coat'], 0.6, grain=0.3), mat(o['belly'], 0.7), mat(o['wing'], 0.75)
    body = V(0, 0.1, 1.25)
    ball(body, (0.62, 1.0, 0.62), coat, 4)
    ball(body + V(0, -0.25, -0.18), (0.48, 0.72, 0.48), belly, 4)
    pts = [body + V(0, -0.75, 0.2), body + V(0, -1.25, 0.75), body + V(0, -1.35, 1.4), body + V(0, -1.7, 1.75)]
    rings([(pts[0], 0.36, 0.38), (pts[1], 0.25, 0.27), (pts[2], 0.19, 0.2), (pts[3], 0.17, 0.18)], coat, 16)
    rings([(pts[0] + V(0, -0.14, -0.08), 0.24, 0.26), (pts[1] + V(0, -0.1, -0.05), 0.17, 0.19), (pts[2] + V(0, -0.1, -0.02), 0.13, 0.14)], belly, 12)
    head = pts[3]
    ball(head, (0.24, 0.3, 0.22), coat)
    rings([(head + V(0, -0.15, 0), 0.19, 0.15), (head + V(0, -0.55, -0.08), 0.11, 0.09), (head + V(0, -0.66, -0.09), 0.07, 0.05)], coat, 12)
    rings([(head + V(0, -0.1, -0.17), 0.14, 0.07), (head + V(0, -0.5, -0.27), 0.07, 0.04)], belly, 10)
    eyes((0, head.y - 0.27, head.z + 0.08), 0.14, 0.045, o['eyes'], 5.0)
    for k in range(5):
        for sx in (-1, 1):
            p = head + V(sx * 0.085, -0.22 - k * 0.08, -0.11)
            cone(p, p + V(0, 0, -0.09), 0.022, mat(BONE), 5)
    for sx in (-1, 1):
        for k in range(o.get('horns', 2)):
            a = head + V(sx * 0.16, 0.08 + k * 0.05, 0.13 - k * 0.08)
            rings([(a, 0.07, 0.07), (a + V(sx * 0.18, 0.3, 0.2 - k * 0.05), 0.045, 0.045), (a + V(sx * 0.2, 0.68 - k * 0.12, 0.32 - k * 0.14), 0.004, 0.004)], mat(o['horn'], 0.4), 8)
        for front, y in ((True, -0.5), (False, 0.65)):
            top = body + V(sx * 0.45, y, -0.2)
            knee = V(sx * 0.7, body.y + y + (-0.12 if front else 0.2), 0.58)
            foot = V(sx * 0.68, body.y + y - 0.08, 0.1)
            ball(top, (0.22, 0.3, 0.34), coat)
            tube(top, knee, 0.19, 0.11, coat)
            tube(knee, foot, 0.11, 0.09, coat)
            for k in (-1, 0, 1):
                cone(foot + V(k * 0.07, -0.05, 0), foot + V(k * 0.12, -0.3, -0.09), 0.045, mat(o['horn']), 6)
        S = o.get('span', 2.6)
        root, elbow, wrist = body + V(sx * 0.42, -0.25, 0.4), body + V(sx * S * 0.45, 0.1, 1.45), body + V(sx * S * 0.72, 0.0, 1.85)
        tips = [body + V(sx * S * 1.12, 0.25, 1.3), body + V(sx * S * 1.0, 0.65, 0.45), body + V(sx * S * 0.68, 0.9, 0.1)]
        low = body + V(sx * 0.45, 0.7, 0.2)
        if o.get('torn'):
            slab([root, elbow, wrist, tips[0], body + V(sx * S * 0.8, 0.35, 1.25), tips[1], body + V(sx * S * 0.62, 0.55, 0.85), tips[2], body + V(sx * S * 0.34, 0.6, 0.75), low], 0.02, mem)
        else:
            slab([root, elbow, wrist, tips[0], body + V(sx * S * 0.95, 0.5, 0.95), tips[1], body + V(sx * S * 0.72, 0.75, 0.5), tips[2], body + V(sx * S * 0.38, 0.75, 0.45), low], 0.02, mem)
        tube(root, elbow, 0.11, 0.08, coat)
        tube(elbow, wrist, 0.08, 0.06, coat)
        for t in tips:
            tube(wrist, t, 0.045, 0.01, coat, 8)
        cone(wrist, wrist + V(sx * 0.08, -0.08, 0.28), 0.045, mat(o['horn']), 6)
    tail = [body + V(0, 0.8, 0), body + V(0.15, 1.6, -0.45), body + V(0.75, 2.05, -0.8), body + V(1.5, 1.75, -0.95), body + V(1.95, 1.15, -0.85)]
    rings([(p, r, r) for p, r in zip(tail, (0.42, 0.26, 0.16, 0.09, 0.03))], coat, 14)
    spine = [head + V(0, 0.15, 0.17), pts[2] + V(0, 0.18, 0.05), pts[1] + V(0, 0.24, 0.08), body + V(0, -0.4, 0.62), body + V(0, 0.25, 0.64), body + V(0, 0.85, 0.35), tail[1] + V(0, 0, 0.26), tail[2] + V(0, 0, 0.16)]
    for a, b in zip(spine, spine[1:]):
        for k in range(3):
            p = a.lerp(b, k / 3)
            cone(p - V(0, 0, 0.05), p + V(0, 0.14, o.get('spine', 0.22)), 0.06, mat(o['horn'], 0.4, glow=o.get('spine_glow', 0.0)), 5)
    if o.get('crystals'):
        crystals(body + V(0, 0.1, 0.55), 24, 0.4, 0.55, o['crystals'])
    if o.get('mane'):
        rnd = random.Random(9)
        for _ in range(130):
            f = rnd.random()
            p = head.lerp(pts[1], f) + V(rnd.uniform(-0.18, 0.18), 0.16, rnd.uniform(-0.05, 0.14))
            cone(p, p + V(rnd.uniform(-0.15, 0.15), 0.3, rnd.uniform(-0.05, 0.15)), 0.04, mat(o['mane']), 5)


def troll(o):
    """Voûté, la tête basse et en avant, de longs bras aux poings énormes."""
    skin = mat(o['skin'], 0.9, grain=0.3)
    belly = mat(o.get('belly', o['skin']), 0.9)
    dark = mat('2a2418')
    for sx in (-1, 1):
        tube((sx * 0.34, 0.12, 1.0), (sx * 0.46, -0.05, 0.55), 0.23, 0.17, skin)
        tube((sx * 0.46, -0.05, 0.55), (sx * 0.48, 0.08, 0.14), 0.17, 0.14, skin)
        ball((sx * 0.5, -0.08, 0.1), (0.2, 0.3, 0.11), skin)
        for k in (-1, 0, 1):
            cone((sx * 0.5 + k * 0.1, -0.32, 0.09), (sx * 0.5 + k * 0.12, -0.46, 0.02), 0.04, mat(BONE))
    ball((0, 0.1, 1.2), (0.55, 0.45, 0.42), skin, 4)
    ball((0, -0.14, 1.18), (0.42, 0.32, 0.36), belly, 4)
    ball((0, 0.16, 1.75), (0.78, 0.52, 0.55), skin, 4)
    head = V(0, -0.46, 1.9)
    ball(head, (0.33, 0.31, 0.29), skin, 4)
    ball(head + V(0, -0.1, -0.19), (0.3, 0.24, 0.16), skin)
    ball(head + V(0, -0.31, -0.02), (0.1, 0.11, 0.13), skin)
    for sx in (-1, 1):
        ball(head + V(sx * 0.13, -0.27, 0.08), (0.055, 0.03, 0.045), mat(o.get('eyes', 'ffc020'), glow=4.0))
        tube(head + V(sx * 0.03, -0.29, 0.17), head + V(sx * 0.25, -0.22, 0.14), 0.055, 0.045, skin)
        cone(head + V(sx * 0.16, -0.27, -0.2), head + V(sx * 0.2, -0.36, 0.0), 0.05, mat(BONE))
        cone(head + V(sx * 0.27, 0, 0.04), head + V(sx * 0.66, 0.1, 0.2), 0.1, skin)
        sh = V(sx * 0.74, 0.08, 1.9)
        ball(sh, 0.29, skin)
        elbow = V(sx * 1.05, 0.0, 1.22)
        hand = V(sx * 1.02, -0.32, 0.52)
        tube(sh, elbow, 0.23, 0.17, skin)
        tube(elbow, hand, 0.17, 0.2, skin)
        tube(elbow.lerp(hand, 0.62), elbow.lerp(hand, 0.86), 0.225, 0.225, mat('4a3020', 0.7), caps=False)
        ball(hand, (0.25, 0.25, 0.23), skin)
        for k in (-1, 0, 1):
            ball(hand + V(k * 0.11, -0.19, -0.08), 0.08, skin, 2)
    box((0, -0.19, 1.3), (0.02, 0.02, 0.02), dark)
    rings([((0, 0.08, 1.04), 0.54, 0.45), ((0, 0.08, 0.9), 0.58, 0.48)], mat('4a3020', 0.7), 18)
    rnd = random.Random(3)
    for k in range(18):
        a = k * math.tau / 18
        top = V(math.cos(a) * 0.55, 0.08 + math.sin(a) * 0.46, 0.95)
        low = top + V(math.cos(a) * 0.06, math.sin(a) * 0.05, -rnd.uniform(0.28, 0.45))
        cone(top, low, 0.11, mat(o.get('hide', '6a4a2a'), 0.95, grain=0.35), 5)
    if o.get('moss'):
        for _ in range(130):
            d = V(rnd.uniform(-1, 1), rnd.uniform(-0.2, 1), rnd.uniform(0.2, 1)).normalized()
            ball(V(d.x * 0.76, 0.16 + d.y * 0.5, 1.75 + d.z * 0.54), rnd.uniform(0.05, 0.11), mat(o['moss'], 1.0), 2, False)
        for k in range(3):
            c = V(-0.35 + k * 0.14, 0.12, 2.3 - k * 0.02)
            tube(c, c + V(0, 0, 0.1), 0.018, 0.018, mat(BONE))
            ball(c + V(0, 0, 0.13), (0.07, 0.07, 0.045), mat('c0402a'))
    if o.get('retouche'):
        retouche_troll(o, head, rnd)
    if o.get('crystals'):
        crystals(V(0, 0.28, 2.18), 26, 0.55, 0.5, o['crystals'])
    if o.get('mohawk'):
        for k in range(10):
            a = -0.4 + k * 0.22
            q = head + V(0, math.sin(a) * 0.3, math.cos(a) * 0.28)
            cone(q, q + V(0, math.sin(a) * 0.22, math.cos(a) * 0.22), 0.07, mat(o['mohawk']), 6)
    if o.get('skulls'):
        for k in range(5):
            q = V((k - 2) * 0.21, -0.42 + abs(k - 2) * 0.05, 0.9)
            ball(q, (0.1, 0.09, 0.11), mat(BONE), 2)
            eyes((q.x, q.y - 0.085, q.z), 0.036, 0.024, '181410')
        for k in range(2):
            sx = -1 if k else 1
            ball(V(sx * 0.8, 0.05, 2.14), (0.2, 0.19, 0.18), mat(BONE))
            eyes((sx * 0.8, -0.12, 2.14), 0.07, 0.045, '181410')
    hand = V(1.02, -0.32, 0.52)
    if o.get('weapon') == 'club':
        tip = V(1.45, -0.75, 1.5)
        tube(hand + V(-0.08, 0.1, -0.2), tip, 0.08, 0.22, mat('6e4a2b'))
        for k in range(9):
            q = hand.lerp(tip, 0.72 + (k % 3) * 0.11)
            a = k * 2.1
            cone(q, q + V(math.cos(a) * 0.38, math.sin(a) * 0.38, 0.05), 0.05, mat(IRON, 0.4, 0.8), 5)
    elif o.get('weapon') == 'axe':
        top = V(1.2, -0.45, 1.8)
        tube(hand + V(-0.05, 0.05, -0.35), top, 0.06, 0.06, mat('6e4a2b'))
        for sx in (-1, 1):
            slab([top, top + V(sx * 0.42, 0, 0.26), top + V(sx * 0.52, 0, -0.08), top + V(sx * 0.4, 0, -0.42), top + V(0, 0, -0.26)], 0.05, mat('aab4bd', 0.35, 0.85))


def retouche_troll(o, head, rnd):
    """Retouches du troll choisi : mousse tombante, champignons, verrues, ceinture et regard."""
    skin, dark = mat(o['skin'], 0.9, grain=0.3), mat(o['shade'], 0.95, grain=0.3)
    moss, leather = mat(o['moss'], 1.0, grain=0.4), mat('3c2818', 0.7)
    # arcades sourcilières, bouche, narines
    for sx in (-1, 1):
        tube(head + V(sx * 0.02, -0.31, 0.15), head + V(sx * 0.27, -0.23, 0.18), 0.07, 0.05, dark)
        ball(head + V(sx * 0.045, -0.41, -0.05), 0.025, mat('1c160e'), 2)
        ear = head + V(sx * 0.46, 0.05, 0.08)
        rings([(ear + V(0, -0.05, -0.04), 0.05, 0.02), (ear + V(0, -0.05, -0.1), 0.05, 0.02)], mat('b8923a', 0.3, 0.9), 10, False)
    tube(head + V(-0.17, -0.3, -0.17), head + V(0.17, -0.3, -0.17), 0.025, 0.025, mat('241a12'))
    # verrues et taches sur les épaules et les bras
    for sx in (-1, 1):
        for _ in range(14):
            d = V(sx * rnd.uniform(0.1, 1), rnd.uniform(-1, 0.3), rnd.uniform(-0.4, 1)).normalized()
            ball(V(sx * 0.74, 0.08, 1.9) + d * 0.285, rnd.uniform(0.022, 0.045), dark, 2, False)
    # mousse qui pend des épaules et du dos
    for _ in range(46):
        a = rnd.uniform(0.05, math.pi - 0.05)
        top = V(math.cos(a) * 0.9, 0.16 + math.sin(a) * 0.5, rnd.uniform(1.72, 2.0))
        cone(top, top + V(math.cos(a) * 0.03, 0.03, -rnd.uniform(0.18, 0.42)), rnd.uniform(0.035, 0.065), moss, 5)
    # grappe de champignons sur l'épaule
    for x, y, z, r in ((0.78, 0.06, 2.14, 0.16), (0.95, 0.12, 2.07, 0.11), (0.66, 0.2, 2.16, 0.09), (-0.82, 0.14, 2.1, 0.08)):
        tube(V(x, y, z - 0.02), V(x, y, z + r * 1.2), r * 0.28, r * 0.22, mat(BONE))
        cap = V(x, y, z + r * 1.3)
        ball(cap, (r, r, r * 0.62), mat('b83a26', 0.7))
        for k in range(5):
            a = k * 1.3
            ball(cap + V(math.cos(a) * r * 0.55, math.sin(a) * r * 0.55, r * 0.48), r * 0.13, mat(BONE), 2)
    # bandoulière à pierre gravée, ceinture et crâne
    strap = [V(-0.62, -0.2, 2.05), V(-0.3, -0.42, 1.68), V(0.05, -0.48, 1.38), V(0.42, -0.36, 1.08)]
    for p, q in zip(strap, strap[1:]):
        tube(p, q, 0.055, 0.055, leather)
    ball(strap[2] + V(0, -0.05, 0), (0.11, 0.06, 0.13), mat('7a8078', 0.9, grain=0.4), 2, False)
    ball(strap[2] + V(0, -0.115, 0), (0.035, 0.012, 0.06), mat('8fe3d6', 0.3, glow=2.5), 2)
    ball(V(-0.27, -0.42, 0.9), (0.13, 0.11, 0.14), mat(BONE), 3)
    eyes((-0.27, -0.525, 0.91), 0.048, 0.033, '181410')
    # gourdin plus lourd, lié de cuir
    hand, tip = V(1.02, -0.32, 0.52), V(1.55, -0.78, 1.72)
    tube(hand + V(-0.08, 0.1, -0.2), hand.lerp(tip, 0.55), 0.09, 0.13, mat('6e4a2b', grain=0.4))
    tube(hand.lerp(tip, 0.55), tip, 0.19, 0.27, mat('5c3e24', grain=0.5))
    ball(tip, (0.27, 0.27, 0.24), mat('5c3e24', grain=0.5))
    for f in (0.57, 0.93):
        tube(hand.lerp(tip, f - 0.03), hand.lerp(tip, f + 0.03), 0.3 if f > 0.8 else 0.21, 0.3 if f > 0.8 else 0.21, leather, caps=False)
    for k in range(13):
        q = hand.lerp(tip, 0.66 + (k % 3) * 0.12)
        a = k * 2.4
        cone(q, q + V(math.cos(a) * 0.45, math.sin(a) * 0.45, 0.06), 0.055, mat(IRON, 0.4, 0.8), 6)


def mage(o):
    d = dict(build='rustique', cloth=o['robe'], cloth2=o['robe'], trim=o['trim'], pants=o['robe'], skirt=1.0, hem=True, belt=o.get('belt', '4a3424'), cape=o.get('cape', ''), cape_len=0.96,
             cape_wide=1.1, adjust={'h': 2.15}, fat=o.get('fat', 1.0), skin=o.get('skin', 'c8b4a8'), eyes=o['eyes'], eye_glow=5.0, frown=0.3, hair_style=o.get('hair_style', 'long'), hair='e8e4dc',
             beard=o.get('beard', 'long'), beard_color=o.get('beard_color', 'e8e4dc'), hat=o.get('hat'), hat_color=o['robe'], hat_trim=o['trim'], nose=1.5, pose={'r': 'hold', 'l': 'up'},
             props=[('staff', 'r', o['glow'], 0.95)])
    d.update(o.get('wear', {}))
    s = people.build(d)
    for k in range(7):
        a = k * math.tau / 7
        c = V(math.cos(a) * 0.85, math.sin(a) * 0.5, 1.45 + math.sin(a * 2) * 0.3)
        rocks(c, 0.09, o.get('stone', '6a6e72'), k)
        ball(c + V(0, -0.085, 0), 0.02, mat(o['glow'], glow=6.0), 2)
    ball(s.hands['l'] + V(0, 0, 0.2), 0.08, mat(o['glow'], glow=6.0))


def knight(o):
    d = dict(build='rustique', cloth=o['under'], pants=o['under'], armor='plate', armor_color=o['metal'], ridge=o['trim'], greaves=o['metal'], gloves=o['glove'], pauldron_size=o.get('pauldron', 1.6),
             spikes=o.get('spikes', True), skirt=0.5, hat=o['helm'], hat_color=o['metal'], hat_trim=o['trim'], hair_style='bald', eyes=o['eyes'], eye_glow=7.0, cape=o['cape'], cape_len=0.96,
             tattered=True, cape_wide=1.2, adjust={'h': 2.3, 'w': 1.45, 'limb': 1.35, 'hand': 1.4}, pose={'r': 'hold', 'l': 'hold'}, props=o['props'])
    d.update(o.get('wear', {}))
    s = people.build(d)
    if o.get('crystals'):
        crystals(V(0, 0.2, s.z(0.95)), 14, 0.35, 0.35, o['crystals'])


FORMS = {'quad': quad, 'bat': bat, 'spider': spider, 'golem': golem, 'dragon': dragon, 'troll': troll, 'mage': mage, 'knight': knight}
