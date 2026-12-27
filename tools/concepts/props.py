"""Accessoires des propositions : chacun se pose dans une main, au dos ou à la ceinture."""
import math
from mathutils import Vector
from forge import mat, ball, box, tube, cone, rings, slab
from people import iron, IRON, STEEL, GOLD, WOOD, LEATHER, BONE

PROPS = {}


def prop(f):
    PROPS[f.__name__] = f
    return f


def V(*a):
    return Vector(a)


def shaft(s, side, top, low, r=0.018, color=WOOD):
    h = s.hands[side]
    a, b = h + V(0, -0.02, -low), h + V(0, -0.02, top)
    tube(a, b, r, r, mat(color), 8)
    return b


@prop
def pitchfork(s, side='r'):
    t = shaft(s, side, 0.85, s.hands[side].z - 0.03)
    tube(t + V(-0.1, 0, 0), t + V(0.1, 0, 0), 0.015, 0.015, iron())
    for x in (-0.1, 0, 0.1):
        cone(t + V(x, 0, 0), t + V(x * 1.1, 0, 0.26), 0.016, iron(STEEL))


@prop
def scythe(s, side='r'):
    t = shaft(s, side, 0.9, s.hands[side].z - 0.03)
    pts = [t + V(0, 0, 0.02), t + V(-0.25, -0.02, 0.06), t + V(-0.52, -0.04, -0.06), t + V(-0.66, -0.05, -0.24), t + V(-0.45, -0.04, -0.08), t + V(-0.22, -0.02, -0.04), t + V(0, 0, -0.07)]
    slab(pts, 0.012, iron(STEEL))


@prop
def staff(s, side='r', glow='', top=0.8):
    t = shaft(s, side, top, s.hands[side].z - 0.02, 0.022)
    if glow:
        ball(t + V(0, 0, 0.08), 0.065, mat(glow, 0.2, glow=4.0))
        for k in range(3):
            a = k * 2.1
            tube(t, t + V(math.cos(a) * 0.085, math.sin(a) * 0.085, 0.13), 0.014, 0.008, mat(WOOD))
    else:
        ball(t, 0.04, mat(WOOD))


@prop
def spear(s, side='r', flag=''):
    t = shaft(s, side, 1.05, s.hands[side].z - 0.02)
    cone(t, t + V(0, 0, 0.28), 0.05, iron(STEEL), 4, smooth=False)
    if flag:
        slab([t + V(0, 0, -0.02), t + V(-0.38, 0, -0.1), t + V(-0.26, 0, -0.17), t + V(-0.38, 0, -0.24), t + V(0, 0, -0.26)], 0.008, mat(flag))


@prop
def halberd(s, side='r'):
    t = shaft(s, side, 0.95, s.hands[side].z - 0.02, 0.022)
    slab([t + V(0, 0, 0.02), t + V(-0.2, 0, 0.1), t + V(-0.24, 0, -0.12), t + V(0, 0, -0.16)], 0.016, iron(STEEL))
    cone(t, t + V(0, 0, 0.3), 0.035, iron(STEEL), 4, smooth=False)
    cone(t + V(0, 0, -0.06), t + V(0.13, 0, -0.04), 0.03, iron(), 4, smooth=False)


def blade(h, length, width, m, guard=GOLD, down=True, lean=0.25, curve=0.0):
    d = V(0, -lean, -1 if down else 1).normalized()
    a = h + d * 0.06
    x = V(1, 0, 0)
    pts = [a - x * width, a + d * length * 0.6 - x * (width * 0.9 + curve * 0.3), a + d * length - x * curve, a + d * length * 0.6 + x * (width * 0.9 - curve * 0.6), a + x * width]
    slab(pts, 0.014, m)
    tube(a - x * width * 3, a + x * width * 3, 0.014, 0.014, iron(guard), 8)
    tube(h - d * 0.09, a, 0.016, 0.016, mat(LEATHER), 8)
    ball(h - d * 0.11, 0.028, iron(guard), 2)


@prop
def sword(s, side='r', color=STEEL, length=0.75, glow=0.0):
    blade(s.hands[side], length, 0.032, mat(color, 0.2, glow=glow) if glow else iron(color))


@prop
def greatsword(s, side='r', color=STEEL, glow=0.0):
    h = s.hands[side]
    blade(h, h.z - 0.08, 0.06, mat(color, 0.2, glow=glow) if glow else iron(color), IRON, lean=0.1)


@prop
def sabre(s, side='r'):
    blade(s.hands[side], 0.68, 0.04, iron(STEEL), curve=0.14)


@prop
def dagger(s, side='r'):
    blade(s.hands[side], 0.28, 0.024, iron(STEEL), IRON, lean=0.6)


@prop
def axe(s, side='r', double=False, big=1.0):
    t = shaft(s, side, 0.42 * big, 0.25, 0.02)
    for sx in ((-1, 1) if double else (-1,)):
        slab([t + V(0, 0, -0.02), t + V(sx * 0.2 * big, 0, 0.09 * big), t + V(sx * 0.24 * big, 0, -0.1), t + V(sx * 0.19 * big, 0, -0.24 * big), t + V(0, 0, -0.13)], 0.02, iron(STEEL))


@prop
def club(s, side='r'):
    h = s.hands[side]
    a, b = h + V(0, 0, 0.1), h + V(0, -0.2, -0.52)
    tube(a, b, 0.025, 0.07, mat(WOOD))
    for k in range(6):
        p = a.lerp(b, 0.75 + (k % 3) * 0.1)
        ang = k * 1.1
        cone(p, p + V(math.cos(ang) * 0.14, math.sin(ang) * 0.14, 0), 0.018, iron(), 5)


@prop
def bow(s, side='l', color=WOOD):
    h = s.hands[side]
    pts = [h + V(0, -0.02 - math.cos(k / 8 * 2.4 - 1.2) * 0.2 + 0.2, k / 8 * 1.3 - 0.65) for k in range(9)]
    pts = [h + V(0, -0.2 * (1 - ((k - 4) / 4) ** 2) + 0.02, (k - 4) * 0.16) for k in range(9)]
    for a, b in zip(pts, pts[1:]):
        tube(a, b, 0.018, 0.018, mat(color), 8)
    tube(pts[0], pts[-1], 0.004, 0.004, mat(BONE), 5)


@prop
def quiver(s, color=LEATHER):
    a, b = V(-0.12, 0.2 * s.w, s.z(0.2)), V(0.14, 0.2 * s.w, s.z(1.0))
    tube(a, b, 0.055, 0.065, mat(color))
    for k in range(5):
        p = b + V((k - 2) * 0.022, (k % 2) * 0.03, 0)
        tube(p, p + V((k - 2) * 0.01, 0, 0.2), 0.007, 0.007, mat(WOOD), 5)
        cone(p + V((k - 2) * 0.01, 0, 0.14), p + V((k - 2) * 0.012, 0, 0.24), 0.026, mat('b8432f' if k % 2 else 'e8efee'), 4)


@prop
def shield(s, side='l', kind='round', color='7a2b22', boss=GOLD, emblem='e8efee'):
    h = s.hands[side]
    sx = -1 if side == 'l' else 1
    c = h + V(sx * 0.07, -0.08, 0.1)
    if kind == 'round':
        rings([(c + V(0, 0.02, 0), 0.27, 0.27), (c + V(0, -0.02, 0), 0.265, 0.265)], mat(color), 26)
        rings([(c + V(0, -0.022, 0), 0.275, 0.275), (c + V(0, -0.035, 0), 0.245, 0.245)], iron(), 26)
        rings([(c + V(0, -0.02, 0), 0.24, 0.24), (c + V(0, -0.038, 0), 0.23, 0.23)], mat(color), 26)
        ball(c + V(0, -0.045, 0), (0.07, 0.05, 0.07), iron(boss))
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4
            box(c + V(math.cos(a) * 0.14, -0.042, math.sin(a) * 0.14), (0.085, 0.008, 0.022), mat(emblem), 0.004, (0, -a, 0))
    else:
        big = 1.35 if kind == 'tower' else 1.0
        pts = [(-0.22, 0.3 * big), (0.22, 0.3 * big), (0.22, -0.05 * big), (0.0, -0.38 * big), (-0.22, -0.05 * big)]
        if kind == 'tower':
            pts = [(-0.24, 0.42), (0.24, 0.42), (0.24, -0.5), (-0.24, -0.5)]
        slab([c + V(x, 0, z) for x, z in pts], 0.035, mat(color))
        slab([c + V(x * 0.3, -0.026, z * 0.45) for x, z in [(-0.3, 0.2), (0, 0.45), (0.3, 0.2), (0.14, -0.3), (-0.14, -0.3)]], 0.012, mat(emblem))
        for x, z in pts:
            ball(c + V(x * 0.86, -0.022, z * 0.9), 0.022, iron(boss), 2)


@prop
def lute(s, color='a86a32', strings=BONE):
    c = V(0.02, -0.21 * s.w, s.z(0.32))
    ball(c, (0.17, 0.085, 0.14), mat(color, 0.45))
    ball(c + V(0, -0.084, 0), (0.045, 0.006, 0.045), mat('24160c'))
    end = c + V(-0.36, -0.01, 0.34)
    tube(c + V(-0.1, -0.05, 0.08), end, 0.025, 0.02, mat(WOOD))
    box(end + V(-0.02, 0, 0.04), (0.035, 0.02, 0.05), mat('3a2412'), 0.008, (0, -0.8, 0))
    for k in (-1, 0, 1):
        tube(c + V(0.08 + k * 0.012, -0.095, -0.06 + k * 0.012), end + V(k * 0.008, -0.025, 0), 0.0025, 0.0025, mat(strings), 4)


@prop
def drum(s, color='8e2f22'):
    c = V(0.0, -0.27 * s.w, s.z(0.12))
    rings([(c + V(0, 0, -0.11), 0.15, 0.15), (c, 0.175, 0.175), (c + V(0, 0, 0.11), 0.15, 0.15)], mat(color, 0.5), 22)
    for z in (-0.115, 0.115):
        rings([(c + V(0, 0, z - 0.008), 0.158, 0.158), (c + V(0, 0, z + 0.008), 0.158, 0.158)], mat(BONE), 22)
    tube(V(-s.sw * 0.7, -0.14, s.z(0.95)), c + V(0.14, 0, 0.1), 0.012, 0.012, mat(LEATHER), 6)


@prop
def flute(s):
    a = s.head + V(0, -s.hr * 1.05, -s.hr * 0.55)
    tube(a, a + V(0.12, -0.25, -0.22), 0.017, 0.022, mat('c89a5a'), 8)


@prop
def mug(s, side='r', foam='f2ead6'):
    c = s.hands[side] + V(0, -0.05, 0.04)
    rings([(c + V(0, 0, -0.08), 0.052, 0.052), (c + V(0, 0, 0.08), 0.056, 0.056)], mat(WOOD, 0.5), 16)
    for z in (-0.05, 0.05):
        rings([(c + V(0, 0, z - 0.008), 0.059, 0.059), (c + V(0, 0, z + 0.008), 0.059, 0.059)], iron(), 16)
    ball(c + V(0, 0, 0.09), (0.052, 0.052, 0.032), mat(foam, 0.9))


@prop
def hammer(s, side='r'):
    t = shaft(s, side, 0.2, 0.14)
    box(t, (0.1, 0.05, 0.05), iron(), 0.012)


@prop
def basket(s, side='l', fill='c23a2a'):
    c = s.hands[side] + V(0, -0.02, -0.14)
    rings([(c + V(0, 0, -0.09), 0.1, 0.09), (c + V(0, 0, 0.05), 0.15, 0.13)], mat('a98350'), 18)
    for k in range(9):
        a = k * 0.72
        ball(c + V(math.cos(a) * 0.075 * (k % 2 + 0.4), math.sin(a) * 0.06 * (k % 2 + 0.4), 0.065), 0.04, mat(fill, 0.5), 2)
    pts = [c + V(math.cos(math.pi * k / 6) * 0.14, 0, 0.05 + math.sin(math.pi * k / 6) * 0.15) for k in range(7)]
    for a, b in zip(pts, pts[1:]):
        tube(a, b, 0.013, 0.013, mat('8a6838'), 6)


@prop
def sack(s, side='back', color='b09a6a'):
    c = V(0.02, 0.27 * s.w + 0.05, s.z(0.6)) if side == 'back' else s.hands[side] + V(0, 0, -0.2)
    ball(c, (0.21, 0.17, 0.24), mat(color, 0.95, grain=0.25))
    cone(c + V(0, 0, 0.2), c + V(0, 0, 0.33), 0.05, mat(color), 10, 0.075)
    rings([(c + V(0, 0, 0.21), 0.062, 0.062), (c + V(0, 0, 0.24), 0.062, 0.062)], mat(LEATHER), 12)


@prop
def backframe(s):
    """Hotte de colporteur chargée de rouleaux, casseroles et lanterne."""
    y = 0.24 * s.w + 0.06
    for x in (-0.19, 0.19):
        tube(V(x, y, s.z(0.0)), V(x, y + 0.03, s.z(1.55)), 0.022, 0.022, mat(WOOD))
    for k, col in enumerate(('8a6a42', '5d7a6a', 'a04a32', 'c2a25a')):
        z = s.z(0.15 + k * 0.33)
        tube(V(-0.24, y + 0.07, z), V(0.24, y + 0.07, z), 0.085 - k * 0.008, 0.085 - k * 0.008, mat(col))
    ball(V(0.29, y, s.z(0.5)), (0.08, 0.08, 0.06), iron('9a6a3a'))
    ball(V(-0.29, y, s.z(1.05)), (0.055, 0.055, 0.075), mat('ffc75a', 0.3, glow=3.0))


@prop
def pouch(s, color=LEATHER, side=1, coins=False):
    c = V(side * s.sw * 0.82 * s.belly, -0.1 * s.w, s.z(-0.02))
    ball(c, (0.065, 0.055, 0.08), mat(color))
    cone(c + V(0, 0, 0.06), c + V(0, 0, 0.11), 0.02, mat(color), 8, 0.035)
    if coins:
        for k in range(4):
            ball(c + V(-0.01 + k * 0.012, -0.05, -0.08 - k * 0.012), (0.022, 0.008, 0.022), iron(GOLD), 2)


@prop
def keys(s):
    c = V(-s.sw * 0.6, -0.14 * s.w * s.belly, s.z(0.02))
    for k in range(3):
        tube(c, c + V((k - 1) * 0.035, -0.01, -0.13), 0.008, 0.008, iron(GOLD), 6)
        box(c + V((k - 1) * 0.035, -0.012, -0.14), (0.018, 0.006, 0.012), iron(GOLD), 0.003)


@prop
def torch(s, side='l'):
    t = shaft(s, side, 0.3, 0.14)
    for k, (col, r) in enumerate((('ff6a10', 0.08), ('ffb030', 0.055), ('ffe890', 0.03))):
        cone(t + V(0, -0.01 * k, 0.0), t + V(0.01 * k, 0, 0.22 - k * 0.03), r, mat(col, 0.5, glow=3.0 + k), 8)


@prop
def lantern(s, side='l'):
    c = s.hands[side] + V(0, -0.02, -0.16)
    ball(c, (0.05, 0.05, 0.07), mat('ffc75a', 0.3, glow=4.0))
    for z in (-0.08, 0.08):
        rings([(c + V(0, 0, z - 0.012), 0.065, 0.065), (c + V(0, 0, z + 0.012), 0.065, 0.065)], iron(), 6, False)
    for k in range(4):
        a = k * math.pi / 2 + 0.8
        tube(c + V(math.cos(a) * 0.055, math.sin(a) * 0.055, -0.08), c + V(math.cos(a) * 0.055, math.sin(a) * 0.055, 0.08), 0.007, 0.007, iron(), 5)
    tube(c + V(0, 0, 0.08), s.hands[side], 0.006, 0.006, iron(), 5)


@prop
def net(s):
    c = V(-s.sw * 0.95, 0.02, s.z(0.95))
    for k in range(7):
        tube(c + V(-0.12 + k * 0.04, -0.17, -0.25), c + V(-0.05 + k * 0.035, 0.15, -0.2), 0.006, 0.006, mat('b7a985'), 5)
        tube(c + V(-0.1, -0.17 + k * 0.05, -0.02 - k * 0.04), c + V(0.14, -0.17 + k * 0.05, -0.06 - k * 0.035), 0.006, 0.006, mat('b7a985'), 5)
    for k in range(3):
        ball(c + V(-0.08 + k * 0.08, -0.18, -0.26), 0.035, mat('5d8a7a', 0.25), 2)


@prop
def hook(s, side='l'):
    h = s.hands[side]
    pts = [h + V(0, -0.02, 0.05), h + V(0, -0.02, -0.14), h + V(-0.02, -0.07, -0.22), h + V(-0.03, -0.14, -0.18), h + V(-0.03, -0.15, -0.1)]
    for a, b in zip(pts, pts[1:]):
        tube(a, b, 0.019, 0.014, iron(), 8)


@prop
def apron(s, color='cbbd9c'):
    from people import panel
    panel(s, color, -0.55, 0.42, 0.19 * s.w * s.belly, 0.13 * s.w, 0.04 + 0.04 * s.d.get('skirt', 0.22))


@prop
def bandolier(s, color=LEATHER, studs=STEEL):
    a, b = V(-s.sw * 0.8, -0.14 * s.w, s.z(0.92)), V(s.sw * 0.7, -0.15 * s.w * s.belly, s.z(0.14))
    mid = a.lerp(b, 0.5) + V(0, -0.035, 0)
    for p, q in ((a, mid), (mid, b)):
        tube(p, q, 0.026, 0.026, mat(color), 8)
    for k in range(5):
        ball(a.lerp(b, 0.15 + k * 0.17) + V(0, -0.055, 0), 0.018, iron(studs), 2)


@prop
def necklace(s, color=GOLD, gem='2aa0c8'):
    for k in range(13):
        a = (k - 6) / 6
        ball(V(a * 0.12 * s.w, -0.15 * s.w - 0.01, s.z(0.72) + abs(a) ** 2 * s.T * 0.24), 0.017, iron(color), 2)
    ball(V(0, -0.17 * s.w, s.z(0.66)), 0.04, mat(gem, 0.1, glow=0.4))


@prop
def horn(s):
    pts = [V(s.sw * 0.95, -0.05, s.z(0.14)), V(s.sw * 1.08, -0.14, s.z(0.02)), V(s.sw * 0.92, -0.23, s.z(0.0))]
    tube(pts[0], pts[1], 0.022, 0.042, mat(BONE, 0.4))
    tube(pts[1], pts[2], 0.042, 0.062, mat(BONE, 0.4))
