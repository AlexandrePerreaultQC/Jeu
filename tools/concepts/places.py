"""Les villages et la ville : 3 propositions chacun, vues d'en haut, de la rue et de l'entrée."""
import math, random
from mathutils import Vector
import forge
from forge import mat, ball, box, tube, cone, rings, slab
from scenery import *

PATH = 'a08a68'


def village_ground(base, road, sea=False, roads=(), square=0):
    def h(x, y):
        z = noise(x, y) * 0.35
        r = math.hypot(x, y)
        if r > 35:
            z += (r - 35) * 0.04 * (1 + noise(x, y, 0.6))
        else:
            z *= 0.25
        if sea and y < -16:
            z = -0.25 * (-16 - y) * 0.6 + 0.0
        return z

    def paint(x, y, z):
        if sea and y < -9:
            return 'cbb488'
        if square and math.hypot(x, y) < square:
            return road
        for pts, w in roads:
            if near_path(x, y, pts, w):
                return road
        return None
    ground(h, base, paint=paint)
    return h


def backdrop(rnd, h, kinds, clear=34, n=420):
    forest(rnd, n, (-110, 110, -18, 110), kinds, h, lambda x, y: math.hypot(x, y) < clear)


PINE = ('pin', lambda: pine('2a5048'))
PINE_S = ('pin_neige', lambda: pine('27463f', 'e8f0f4'))
OAK = ('chene', lambda: oak('5a7a3a'))
OAK_R = ('chene_roux', lambda: oak('a8622a'))
BIRCH = ('bouleau', lambda: birch('c8b040'))


def people(rnd, h, n, radius, colors=('8a3a2a', '2a4a6a', '4a6a3a', 'a8842a', '5a3a6a')):
    for _ in range(n):
        a, r = rnd.uniform(0, 6.3), rnd.uniform(2, radius)
        person((math.cos(a) * r, math.sin(a) * r, h(math.cos(a) * r, math.sin(a) * r)), rnd.choice(colors), rnd.uniform(0, 6))


# 39 : village de la côte ------------------------------------------------

def cote_pilotis(rnd):
    sky('jour')
    h = village_ground('7a8a58', PATH, True, [([(0, -9), (0, 30)], 2.0), ([(-18, -4), (18, -4)], 1.6)])
    water(-1.0)
    for i, x in enumerate((-16, -9, -2.5, 8, 15)):
        stamp_house((x, -11 + (i % 2) * 2, 0.1), rnd.uniform(-0.2, 0.2), style='stilts', roof_color='b49a58', wall='8a6e4e', roof_kind='hip', w=4.2)
    for i, (x, y) in enumerate(((-12, 4), (-5, 9), (7, 6), (14, 11), (6, 17))):
        stamp_house((x, y, h(x, y)), rnd.uniform(-0.5, 0.5), style='plank', roof_color='b49a58', wall='9a7a56', roof_kind='hip')
    for k in range(9):
        box((4.0, -16 - k * 1.5, -0.35), (1.1, 0.7, 0.09), mat('7a5a3a'), 0.02)
        for sx in (-1, 1):
            tube((4 + sx, -16 - k * 1.5, -2), (4 + sx, -16 - k * 1.5, 0.1), 0.12, 0.12, mat('5a3e28'), 7)
    boat((8.5, -23, -1.05), 1.6, sail='b8432f')
    boat((-6, -21, -1.05), 0.4)
    boat((-12, -18.5, -0.9), 1.2)
    for x in (-13, -10, -7):
        tube((x, -5.5, 0), (x, -5.5, 2.0), 0.08, 0.08, mat('6e4a2b'), 6)
    for k in range(20):
        tube((-13 + k * 0.32, -5.5, 1.9), (-13 + k * 0.32, -5.5, 0.6), 0.012, 0.012, mat('b7a985'), 4)
    fire((1.5, -2, 0.1))
    people(rnd, h, 9, 13)
    backdrop(rnd, h, [PINE, BIRCH], 28, 260)


def cote_longues(rnd):
    sky('soir')
    h = village_ground('6a7a48', '9a8466', True, [([(0, -9), (0, 26)], 2.2)], square=6)
    water(-1.0, '3a5a72')
    for i, (x, y, t) in enumerate(((-12, -3, 1.35), (-13, 10, 1.75), (12, -3, -1.35), (13, 10, -1.75), (0, 19, 0))):
        stamp_house((x, y, h(x, y)), t, style='log', roof_color='4a6a34', wall='6e4a2b', roof_kind='turf', w=8.0, d=4.6, wall_h=2.0)
    for x in (-2.6, 2.6):
        rings([((x, -8, 0), 0.35, 0.35), ((x, -8, 4.2), 0.25, 0.25)], mat('5a3e28'), 8)
        ball((x, -8, 4.5), (0.45, 0.45, 0.5), mat('7a5a38'))
    tube((-2.8, -8, 3.8), (2.8, -8, 3.8), 0.18, 0.18, mat('5a3e28'), 8)
    boat((-8, -15, -0.75), 0.2, '4a2c1a', 'b8432f', 1.5)
    boat((9, -18, -1.0), 2.9, '4a2c1a', '2a4a6a', 1.3)
    fire((0, 2, 0.1), power=900, big=1.6)
    for x in (-5, 5):
        lamp((x, 9, 0.1))
    people(rnd, h, 12, 9)
    backdrop(rnd, h, [PINE, PINE, BIRCH], 25, 380)


def cote_phare(rnd):
    sky('brume')
    h = village_ground('78867a', '8a8478', True, [([(0, -9), (3, 6), (-4, 20)], 2.0)])
    water(-1.0, '45707c')
    for i, (x, y) in enumerate(((-11, -5), (-5, 2), (-12, 9), (8, 1), (13, 9), (4, 13), (-3, 15), (10, -6))):
        stamp_house((x, y, h(x, y)), rnd.uniform(-0.6, 0.6), style=('stone' if i % 2 else 'plank'), roof_color=('3a4a5a' if i % 2 else '8a3a2e'), wall=('a8a49a' if i % 2 else ['d8d4c4', '6a8a92', 'b86a4a', 'c8a860'][i % 4]), roof_kind='steep', w=3.8, d=3.6)
    for k in range(9):
        rock((17 + rnd.uniform(-2, 3), -17 + rnd.uniform(-2, 3), -0.6), rnd.uniform(1.4, 3.2), '5a6068', k)
    tower((18, -16, 0.8), 1.7, 11, 'e4e2da', 'b8432f')
    ball((18, -17.8, 11.4), 0.55, mat('ffd060', glow=12.0))
    forge.point((18, -18.5, 11.4), 800, 'ffd060')
    church((-16, 18, h(-16, 18)), 0.3, 'b0aca2', '3a4a5a', False)
    boat((-9, -16, -1.0), 1.4, '33586a', 'e8e0cc')
    boat((3, -19, -1.0), 0.7, '6e3a2b')
    wall_line((-20, -10), (-4, -11), 1.0, '8a8a84')
    people(rnd, h, 7, 12)
    backdrop(rnd, h, [PINE], 27, 220)


# 40 : bourg de l'arrière-pays -------------------------------------------

def ring_houses(rnd, h, spots, **k):
    for x, y in spots:
        stamp_house((x, y, h(x, y)), math.atan2(-y, -x) + math.pi / 2 + rnd.uniform(-0.12, 0.12), **k)


def bourg_colombages(rnd):
    sky('jour')
    h = village_ground('728a4a', 'a8946e', roads=[([(0, -40), (0, 40)], 2.2), ([(-40, 0), (40, 0)], 2.2)], square=8)
    for i, (x, y) in enumerate(((-12, -9), (-5, -13), (6, -13), (13, -8), (14, 4), (10, 13), (-3, 14), (-11, 11), (-15, 2), (-19, -14), (19, 14), (18, -16))):
        stamp_house((x, y, h(x, y)), math.atan2(-y, -x) + math.pi / 2, style='timber', roof_color=['9a4430', '8a5a30', 'a85a34'][i % 3], wall='e4d8bc', floors=1 + i % 2, w=5.0)
    well((0, 0, 0.1))
    stall((-5, -3, 0.1), -0.8, 'b8432f', 1)
    stall((5, -3, 0.1), 0.8, '2a5a7a', 2)
    stall((4.5, 5, 0.1), 2.4, '4a6a2a', 3)
    church((-1, 24, h(-1, 24)), 0, 'b8b0a0', '6a3a2a')
    people(rnd, h, 16, 10)
    backdrop(rnd, h, [OAK, OAK, OAK_R], 29, 300)


def bourg_rondins(rnd):
    sky('soir')
    h = village_ground('5e7048', '8a7256', roads=[([(0, -40), (0, 8), (16, 30)], 2.2)], square=9)
    ring_houses(rnd, h, ((-13, -6), (-11, 9), (-1, 15), (11, 10), (14, -5), (-18, -16), (16, -16), (-21, 3), (22, 6)), style='log', roof_color='4a3a32', wall='7a522e', roof_kind='steep', w=5.4, d=4.2)
    stamp_house((0, 7, 0.1), 0, style='log', roof_color='5a3a2a', wall='6a4424', roof_kind='steep', w=9.0, d=5.0, wall_h=3.4, lit=True)
    for i in range(36):
        a = i / 36 * math.tau
        if abs(a - math.pi * 1.5) > 0.22:
            b = (i + 1) / 36 * math.tau
            wall_line((math.cos(a) * 26, math.sin(a) * 26), (math.cos(b) * 26, math.sin(b) * 26), 2.6, '6e4a2b', stakes=True)
    for x in (-4.5, 4.5):
        tower((x, -26, 0), 1.2, 5.5, '6e4a2b', '4a3a32')
        lamp((x * 0.6, -23, 0))
    fire((0, -3, 0.1), power=700, big=1.4)
    for k in range(5):
        for j in range(3 - k // 2):
            tube((-9, -10 + j * 0.45, 0.25 + k * 0.4), (-6, -10 + j * 0.45, 0.25 + k * 0.4), 0.2, 0.2, mat('8a5a34', grain=0.3), 8, False)
    people(rnd, h, 12, 11)
    backdrop(rnd, h, [PINE, PINE, BIRCH], 29, 480)


def bourg_moulin(rnd):
    sky('brume')
    h = village_ground('848e52', 'b0a078', roads=[([(-40, -6), (40, -2)], 2.2), ([(0, -4), (4, 30)], 1.8)])
    for i, (x, y) in enumerate(((-14, 3), (-7, 7), (1, 10), (9, 5), (15, 9), (-9, -13), (8, -12))):
        stamp_house((x, y, h(x, y)), (0 if y > 0 else math.pi) + rnd.uniform(-0.15, 0.15), style='stone', roof_color='b49a50', wall='b4aa94', roof_kind='hip', w=4.8)
    def mill():
        rings([((0, 0, 0), 2.6, 2.6), ((0, 0, 7.5), 1.8, 1.8)], mat('cfc6ae', grain=0.25), 10, False)
        rings([((0, 0, 7.5), 2.2, 2.2), ((0, 0, 10.0), 0.02, 0.02)], mat('6a3a2a'), 10, False)
        for k in range(4):
            a = k * math.pi / 2 + 0.5
            d = Vector((math.cos(a), 0, math.sin(a)))
            s = Vector((-d.z, 0, d.x))
            hub = Vector((0, -2.6, 7.2))
            tube(hub, hub + d * 5.6, 0.1, 0.06, mat('5a3e28'), 6)
            slab([hub + d * 1.2, hub + d * 5.4, hub + d * 5.4 + s * 1.3, hub + d * 1.2 + s * 1.3], 0.05, mat('e8e0cc'))
    stamp('moulin', mill, (-17, 16, h(-17, 16)), 0.2)
    rnd2 = random.Random(5)
    for fx, fy, col in ((-24, -24, 'd8b040'), (-6, -27, '8aa040'), (12, -26, 'd8b040'), (24, 14, '9a6a3a')):
        for i in range(14):
            for j in range(10):
                x, y = fx + i * 1.0 + rnd2.uniform(-0.2, 0.2), fy + j * 1.0
                stamp(('ble', col), lambda: [cone((dx, dy, 0), (dx * 1.4, dy * 1.4, 0.8), 0.07, mat(col), 5) for dx, dy in ((0, 0), (0.2, 0.1), (-0.15, 0.2), (0.05, -0.22))], (x, y, h(x, y)), rnd2.uniform(0, 6))
        fence([(fx - 1, fy - 1), (fx + 14, fy - 1), (fx + 14, fy + 10), (fx - 1, fy + 10), (fx - 1, fy - 1)], h)
    well((3, 1, 0.1), '3a5a5a')
    people(rnd, h, 9, 14)
    backdrop(rnd, h, [OAK, BIRCH, OAK_R], 38, 260)


# 41 : haute ville -------------------------------------------------------

def rampart(wall, roof_color, banner, r=25, h=5.0, sides=10, z=0):
    pts = [(math.cos(math.tau * (i + 0.5) / sides - math.pi / 2 - math.pi / sides) * r, math.sin(math.tau * (i + 0.5) / sides - math.pi / 2 - math.pi / sides) * r) for i in range(sides)]
    pts = [(math.cos(-math.pi / 2 + math.tau * (i + 0.5) / sides) * r, math.sin(-math.pi / 2 + math.tau * (i + 0.5) / sides) * r) for i in range(sides)]
    for i in range(sides):
        a, b = pts[i], pts[(i + 1) % sides]
        if i == sides - 1:  # la porte, au sud
            ax, bx = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
            wall_line(a, tuple(ax.lerp(bx, 0.3))[:2], h, wall)
            wall_line(tuple(ax.lerp(bx, 0.7))[:2], b, h, wall)
            y = a[1]
            for sx in (-1, 1):
                tower((sx * 3.2, y, z), 1.7, h + 2.5, wall, roof_color, banner=banner)
            box((0, y, h + 0.6), (2.0, 0.9, 0.8), mat(wall, grain=0.3), 0.06)
            for sx in (-1, 1):
                box((sx * 2.0, y - 1.4, 2.1), (0.12, 1.3, 2.1), mat('5a3418'), 0.02, (0, 0, sx * 0.45))
        else:
            wall_line(a, b, h, wall)
    for p in pts:
        tower((p[0], p[1], z), 1.5, h + 1.0, wall, roof_color)


def ville_ardoise(rnd):
    sky('jour')
    h = village_ground('72864c', '9a968a', roads=[([(0, -45), (0, -24)], 2.4)], square=25)
    rampart('a6a298', '33475a', '1f4a7a')
    for i, (x, y) in enumerate(((-14, -9), (-7, -14), (8, -14), (15, -8), (15, 4), (10, 13), (-10, 13), (-16, 3), (-7, -4), (8, -4), (-7, 8), (8, 9))):
        stamp_house((x, y, 0.1), 0 if abs(x) < 9 else math.copysign(-math.pi / 2, x), style='stone', roof_color='33475a', wall='bcb6a8', floors=2 + (i % 3 == 0), w=5.0, d=4.2)
    church((0, 14, 0.1), 0, 'c0baac', '33475a')
    well((0, 1, 0.1), '33475a')
    for x in (-2.6, 2.6):
        for y in (-18, -8):
            lamp((x, y, 0.1), power=30)
    stall((-3, 5, 0.1), 1.0, '1f4a7a', 4)
    people(rnd, h, 18, 15)
    backdrop(rnd, h, [OAK, PINE], 33, 260)


def ville_terrasses(rnd):
    sky('soir')
    def h(x, y):
        r = math.hypot(x, y)
        base = 7.0 if r < 9 else 3.5 if r < 18 else 0.0
        return base if r < 40 else noise(x, y) * 0.5 + (r - 40) * 0.05
    ground(h, '6a7a44', n=240, paint=lambda x, y, z: '8a7a68' if math.hypot(x, y) < 27 else None)
    for r, z, n, col in ((9, 3.5, 14, 'b8a888'), (18, 0, 24, 'a89878')):
        for i in range(n):
            a, b = -math.pi / 2 + math.tau * (i + 0.5) / n, -math.pi / 2 + math.tau * (i + 1.5) / n
            if i != n - 1:
                wall_line((math.cos(a) * r, math.sin(a) * r), (math.cos(b) * r, math.sin(b) * r), 3.8, col, z)
    rampart('a89878', '9a3a2a', '8e1420', 27, 4.0, 12)
    for r, z, n, fl in ((14, 3.5, 11, 1), (22.5, 0, 16, 2)):
        for i in range(n):
            a = -math.pi / 2 + math.tau * (i + 0.5) / n + 0.1
            if math.sin(a) > -0.92:
                stamp_house((math.cos(a) * r, math.sin(a) * r, z), a - math.pi / 2 + math.pi, style='timber', roof_color='9a3a2a', wall='e8d4ac', floors=fl, w=4.4, d=3.6, roof_kind='steep')
    church((0, 3, 7.0), 0, 'd0c0a0', '9a3a2a', lit=True)
    for k in range(14):
        box((0, -20 + k * 0.85, 0.15 + k * 0.5), (1.8, 0.45, 0.28), mat('c0b4a0'), 0.03)
    for x in (-2.4, 2.4):
        lamp((x, -22, 0))
    people(rnd, h, 14, 24)
    backdrop(rnd, h, [OAK_R, OAK], 36, 260)


def ville_canaux(rnd):
    sky('nuit')
    def h(x, y):
        r = math.hypot(x, y)
        if abs(x) < 3.0 and r < 26:
            return -1.6
        if 27 < r < 32:
            return -1.8
        return 0.0 if r < 40 else noise(x, y) + (r - 40) * 0.05
    ground(h, '3a5a48', n=200, paint=lambda x, y, z: '6a7078' if math.hypot(x, y) < 27 else None)
    water(-0.8, '12343c', 40)
    rampart('6a7480', '1f5a58', '2a8a80', 25.5, 4.6, 10)
    for i, (x, y) in enumerate(((-8, -15), (-8, -7), (-8, 1), (-8, 9), (8, -15), (8, -7), (8, 1), (8, 9), (-16, -6), (-16, 5), (16, -6), (16, 5))):
        stamp_house((x, y, 0), math.copysign(-math.pi / 2, x), style='timber', roof_color='1f5a58', wall=['5a6a7a', '7a6a6a', '6a7a68'][i % 3], frame='1a1612', floors=2, lit=True, roof_kind='steep', w=5.0, d=4.0)
    for y in (-11, 5):
        box((0, y, 0.15), (3.6, 1.3, 0.2), mat('8a8a84'), 0.08)
        for sx in (-1, 1):
            box((0, y + sx * 1.3, 0.75), (3.6, 0.15, 0.4), mat('7a7a76'), 0.05)
    church((0, 19, 0), 0, '7a8088', '1f5a58', lit=True)
    for y in (-18, -5, 11):
        for x in (-4.0, 4.0):
            lamp((x, y, 0), '7af0e0' if y == -5 else 'ffb040', 140)
    boat((0, -2, -0.85), 1.57, '4a3020', scale=0.8)
    people(rnd, h, 8, 18, ('2a3a5a', '5a2a3a', '3a5a50'))
    backdrop(rnd, h, [PINE], 35, 300)


# 42 : le château --------------------------------------------------------

def keep(x, y, w, d, hh, wall, roof_color, lit=True, banner='8e1420'):
    box((x, y, hh / 2), (w / 2, d / 2, hh / 2), mat(wall, grain=0.3), 0.1)
    rnd = random.Random(int(hh * 7))
    for f in range(int(hh / 3)):
        for k in range(int(w / 2.6)):
            wx = x - w / 2 + 1.5 + k * 2.6
            box((wx, y - d / 2 - 0.03, 2.2 + f * 3.0), (0.28, 0.05, 0.7), mat('ffc870', glow=3.0) if lit and rnd.random() < 0.45 else mat('14161c'), 0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tower((x + sx * w / 2, y + sy * d / 2, 0), 1.8, hh + 3, wall, roof_color, banner=banner if sy < 0 else None)


def chateau_royal(rnd):
    sky('jour')
    h = village_ground('6a8448', 'b0a48c', roads=[([(0, -60), (0, -10)], 3.0)], square=26)
    rampart('c2bcae', '2a4a7a', '8e1420', 30, 6.5, 8)
    keep(0, 8, 16, 10, 13, 'cac4b6', '2a4a7a')
    roof(14.4, 8.6, 6.0, 13, '2a4a7a')
    tower((0, 12, 0), 3.2, 24, 'd0cabc', '2a4a7a', banner='e8b83a')
    for sx in (-1, 1):
        for k in range(4):
            x, y = sx * (6 + k % 2 * 2), -18 + k * 4.5
            rings([((x, y, 0), 0.1, 0.1), ((x, y, 4), 0.07, 0.07)], mat('5a3e28'), 7)
            slab([(x, y, 3.9), (x + sx * 1.5, y, 3.8), (x + sx * 1.5, y, 2.4), (x, y, 2.6)], 0.05, mat('8e1420' if k % 2 else '2a4a7a'))
    box((0, -12, 0.12), (1.4, 14, 0.05), mat('9a1820'), 0.01)
    well((-13, -8, 0))
    stall((14, -6, 0), -1.4, '8e1420', 7)
    people(rnd, h, 14, 20, ('8e1420', '2a4a7a', 'c8a040'))
    backdrop(rnd, h, [OAK], 40, 200)


def chateau_noir(rnd):
    sky('nuit')
    def h(x, y):
        r = math.hypot(x, y)
        if r < 27:
            return 6.0
        if r < 34:
            return 6.0 - (r - 27) * 1.8 if not (abs(x) < 2.5 and y < 0) else 6.0
        return -6.0 if r < 42 else noise(x, y) * 2 + (r - 42) * 0.2
    ground(h, '2a3438', n=220, paint=lambda x, y, z: '50545c' if math.hypot(x, y) < 26 else None)
    water(-4.0, '3a1a14', 41)
    box((0, -34, 5.7), (2.4, 9, 0.3), mat('4a4a4e'), 0.05)
    import forge as F
    for i in range(8):
        a, b = -math.pi / 2 + math.tau * (i + 0.5) / 8, -math.pi / 2 + math.tau * (i + 1.5) / 8
        p, q = (math.cos(a) * 24, math.sin(a) * 24), (math.cos(b) * 24, math.sin(b) * 24)
        if i != 7:
            wall_line(p, q, 7, '666c7c', 6)
        tower((p[0], p[1], 6), 2.0, 11, '5c6276', '262a36')
    for sx in (-1, 1):
        tower((sx * 4, -22.2, 6), 2.2, 13, '5c6276', '262a36', banner='6a0f20')
        fire((sx * 3.6, -27, 6.1), power=900, big=1.3)
    box((0, 8, 14), (6, 5, 8), mat('646a7a', grain=0.3), 0.1)
    for x, y, hh in ((-6, 3, 20), (6, 3, 24), (-6, 13, 26), (6, 13, 18), (0, 9, 33)):
        tower((x, y, 6), 2.0 if x else 2.8, hh - 6, '525868', '262a36', banner='6a0f20' if x == 0 else None)
    for k in range(3):
        for x in (-3, 0, 3):
            box((x, 2.95, 9 + k * 3.5), (0.35, 0.05, 0.9), mat('ff5020', glow=4.0), 0.02)
    crystal((-14, -12, 6), 3.0, 'ff3050')
    crystal((15, -10, 6), 2.5, 'ff3050', seed=4)
    for _ in range(40):
        a, r = rnd.uniform(0, 6.3), rnd.uniform(33, 37)
        if abs(math.cos(a) * r) > 5 or math.sin(a) > 0:
            rock((math.cos(a) * r, math.sin(a) * r, -3), rnd.uniform(1.5, 3), '24262c', rnd.randint(0, 999), (1, 1, 2.2))
    backdrop(rnd, h, [PINE], 50, 200)


def chateau_brume(rnd):
    sky('brume')
    def h(x, y):
        r = math.hypot(x, y)
        if r < 24:
            return 8.0
        if r < 36:
            return max(8.0 - (r - 24) * 0.9, -2)
        return -2 + noise(x, y) * 1.5 + max(r - 55, 0) * 0.25
    ground(h, '7a8a80', n=200, paint=lambda x, y, z: '8a9298' if z > 7.9 or (z < 7.8 and z > 0.5) else None)
    water(-1.4, '6a9aa6', 60)
    for i in range(44):
        a, r = rnd.uniform(0, 6.3), rnd.uniform(25, 31)
        if not (abs(math.cos(a) * r) < 5 and math.sin(a) < 0):
            rock((math.cos(a) * r, math.sin(a) * r, 2), rnd.uniform(2, 4.5), '6a747c', i, (1, 1, 1.5))
    for k in range(24):
        box((0, -22 - k * 0.9, 8.0 - k * 0.42), (2.6, 0.5, 0.25), mat('aab4ba'), 0.04)
    for i in range(12):
        a, b = math.tau * i / 12 - math.pi / 2 + 0.26, math.tau * (i + 1) / 12 - math.pi / 2 + 0.26
        if i != 11:
            wall_line((math.cos(a) * 21, math.sin(a) * 21), (math.cos(b) * 21, math.sin(b) * 21), 4.5, 'b8c4ca', 8)
            tower((math.cos(a) * 21, math.sin(a) * 21, 8), 1.4, 7, 'c4d0d6', '2f6f80')
    for x, y, hh, r in ((0, 6, 26, 3.2), (-7, 2, 17, 2.0), (7, 2, 19, 2.0), (-4, 13, 21, 1.8), (5, 13, 15, 1.8), (-12, -2, 12, 1.5), (12, -2, 13, 1.5)):
        tower((x, y, 8), r, hh, 'd4dee2', '2f6f80', banner='8fe3d6' if x == 0 else None)
    box((0, 6, 14), (7, 5, 6), mat('ccd6da', grain=0.2), 0.1)
    roof(14, 10, 5, 20, '2f6f80')
    for x in (-4.5, -1.5, 1.5, 4.5):
        box((x, 0.95, 14), (0.4, 0.05, 1.3), mat('bff4ee', glow=2.5), 0.02)
    crystal((-14, -13, 8), 3.0, '8af0ff')
    crystal((14, -13, 8), 3.0, '8af0ff', seed=3)
    backdrop(rnd, h, [PINE_S], 45, 320)


def street(z=0.0):
    return ((1.5, -19, z + 2.6), (-0.5, 2, z + 2.6), 28)


PLACES = [
    ('cote', 'Le village de la côte', [
        ('Les pilotis des pêcheurs', cote_pilotis, [((30, -52, 34), (0, -2, 0), 34), ((-18, 0, 2.8), (4, -11, 1.6), 28), ((-2, 26, 8), (1, -10, 0), 30)]),
        ('Les maisons longues', cote_longues, [((34, -44, 32), (0, 3, 0), 34), ((1, -7, 2.4), (0, 12, 2), 26), ((3, -30, 5), (-1, 4, 2), 32)]),
        ('Le port du phare', cote_phare, [((-30, -50, 32), (2, -2, 0), 34), ((2, -14, 2.8), (-5, 6, 2.5), 28), ((-6, -33, 4), (8, -5, 4), 30)])]),
    ('bourg', "Le bourg de l'arrière-pays", [
        ('La place aux colombages', bourg_colombages, [((32, -44, 36), (0, 2, 0), 34), ((2, -17, 2.8), (-1, 8, 3), 26), ((-24, -26, 9), (0, 4, 2), 32)]),
        ('Le fort de rondins', bourg_rondins, [((34, -48, 36), (0, -1, 0), 34), ((1, -16, 2.8), (0, 7, 3), 26), ((3, -43, 4), (0, -10, 3), 34)]),
        ('Le moulin et les champs', bourg_moulin, [((30, -50, 36), (-2, -3, 0), 32), ((14, -5, 2.6), (-8, 4, 3), 26), ((-4, -40, 7), (-6, 2, 3), 30)])]),
    ('ville', 'La haute ville', [
        ("La cité d'ardoise", ville_ardoise, [((40, -50, 46), (0, 0, 0), 36), street(), ((10, -46, 6), (0, -18, 5), 32)]),
        ('La ville en terrasses', ville_terrasses, [((40, -54, 42), (0, 0, 3), 36), ((19, -19, 9), (-1, -2, 7), 24), ((-18, -48, 9), (0, -10, 6), 32)]),
        ('La ville des canaux', ville_canaux, [((30, -50, 42), (0, -1, 0), 36), ((1.2, -19, 3), (0, 4, 1.5), 26), ((-12, -44, 7), (0, -14, 4), 32)])]),
    ('chateau', 'Le château', [
        ('La forteresse royale', chateau_royal, [((52, -66, 50), (0, 0, 4), 38), ((2, -22, 3), (0, 6, 9), 22), ((-16, -54, 7), (0, -4, 9), 30)]),
        ('La citadelle noire', chateau_noir, [((58, -72, 52), (0, 0, 8), 38), ((1, -41, 8.6), (0, -5, 17), 24), ((-32, -56, 14), (0, -2, 14), 30)]),
        ('Le château des brumes', chateau_brume, [((55, -70, 48), (0, 0, 10), 38), ((1, -48, 2), (0, 0, 17), 30), ((-42, -52, 20), (0, 2, 14), 32)])]),
]
PLACE_VIEWS = ("Vue d'en haut", 'Dans la rue', "À l'approche")
