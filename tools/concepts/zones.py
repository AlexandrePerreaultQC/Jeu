"""Les zones de l'île : 3 propositions chacune, vue d'ensemble et vue au sol."""
import math
import forge
from forge import mat, ball, box, tube, cone, rings, slab
from scenery import *
from places import PINE, PINE_S, OAK, OAK_R, BIRCH

ZONE_VIEWS = ("Vue d'ensemble", 'Au sol')
PALM = ('palmier', lambda: palm('4a8a3a'))
DEAD = ('arbre_mort', lambda: dead_tree())
WIDE = ((34, -52, 34), (0, 2, 2), 36)


def dead_tree(color='4a4038'):
    tube((0, 0, 0), (0.1, 0, 3.4), 0.3, 0.12, mat(color))
    for z, dx, dy, dz in ((1.6, 1.3, 0.2, 1.1), (2.2, -1.2, -0.3, 1.0), (2.9, 0.6, -0.6, 1.2), (3.2, -0.5, 0.5, 1.0)):
        tube((0.05, 0, z), (dx, dy, z + dz), 0.11, 0.03, mat(color))


def land(base, height=None, paint=None):
    h = height or (lambda x, y: noise(x, y) * 0.5)
    ground(h, base, paint=paint)
    return h


def woods(rnd, h, kinds, n, clear=lambda x, y: False, area=(-90, 90, -40, 90), scale=(0.8, 1.3)):
    forest(rnd, n, area, kinds, h, clear, scale)


def rocks(rnd, h, n, area, size, color='6a6e72', avoid=lambda x, y: False, squash=(1, 1, 0.8)):
    for _ in range(n):
        x, y = rnd.uniform(area[0], area[1]), rnd.uniform(area[2], area[3])
        if not avoid(x, y):
            rock((x, y, h(x, y)), rnd.uniform(*size), color, rnd.randint(0, 999), squash)


def clearing(r, x0=0, y0=0):
    return lambda x, y: math.hypot(x - x0, y - y0) < r


# 43 : plage de départ ---------------------------------------------------

def shore(sand, grass, sea):
    h = land(grass, lambda x, y: noise(x, y) * 0.3 + max(0, y - 12) * 0.12 if y > -6 else (y + 6) * 0.16,
             lambda x, y, z: sand if y < 6 + noise(x, y) * 3 else None)
    water(-0.5, sea)
    return h


def plage_tropicale(rnd):
    sky('jour')
    h = shore('e0c890', '5a7a42', '2a8a9a')
    woods(rnd, h, [PALM], 60, area=(-60, 60, 1, 18))
    woods(rnd, h, [OAK], 260, area=(-90, 90, 18, 90))
    rocks(rnd, h, 12, (-40, 40, -12, -5), (0.6, 2.2))
    for x, t in ((-9, 1.3), (6, 1.8), (17, 1.1)):
        boat((x, -5.5, -0.35), t, sail='b8432f')
    for x, y in ((-3, 0), (2, 2), (11, 1)):
        box((x, y, h(x, y) + 0.45), (0.55, 0.55, 0.45), mat('8a6a42', grain=0.3), 0.06)
        person((x + 1.2, y - 0.5, h(x + 1.2, y - 0.5)), '2a4a7a', 1.0)


def plage_epaves(rnd):
    sky('brume')
    h = shore('b8ac92', '6a7460', '3a5a62')
    for x, y, t, s in ((-9, -6, 0.3, 3.2), (13, -9, 2.4, 2.4), (20, 3, 1.0, 1.8)):
        boat((x, y, -0.9), t, '4a3a2c', scale=s)
        tube((x, y, 0), (x + 2, y + 1, 7 * s / 2), 0.2, 0.1, mat('3a2e24'), 7)
        slab([(x + 1.2, y + 0.6, 6), (x + 4, y + 0.6, 5.2), (x + 3, y + 0.6, 2.8), (x + 1, y + 0.6, 3.6)], 0.04, mat('cfc8b4'))
    for _ in range(46):
        x, y = rnd.uniform(-30, 30), rnd.uniform(-7, 6)
        a = rnd.uniform(0, 3.1)
        tube((x, y, h(x, y) + 0.1), (x + math.cos(a) * 1.6, y + math.sin(a) * 1.6, h(x, y) + 0.2), 0.11, 0.09, mat('5a4632'), 6)
    rocks(rnd, h, 26, (-45, 45, -15, -2), (0.8, 3.0), '4a5258')
    woods(rnd, h, [PINE, DEAD], 300, area=(-90, 90, 12, 90))


def plage_falaises(rnd):
    sky('soir')
    h = shore('c8a878', '6a7a48', '2a5a7a')
    for x in range(-60, 61, 7):
        if abs(x - 3) > 6:
            rock((x + rnd.uniform(-2, 2), 16 + rnd.uniform(-2, 2), 2), rnd.uniform(5, 7), '8a7a68', x + 99, (0.9, 0.8, 1.5), 0.2)
    for x, y, r in ((-20, -13, 3.2), (-25, -18, 2.0), (23, -15, 3.8)):
        rock((x, y, 0.5), r, '7a6a5a', int(r * 9), (0.7, 0.7, 2.1))
    woods(rnd, h, [PINE, OAK_R], 300, area=(-90, 90, 24, 90))
    fire((0, -1, h(0, -1)), power=500)
    for x, y in ((-2, 0), (2, -0.5), (1, 1.6)):
        person((x, y, h(x, y)), '8a3a2a')
    boat((8, -6, -0.35), 1.7, sail='d8a030')


# 44 : forêt --------------------------------------------------------------

def foret_geants(rnd):
    sky('jour')
    h = land('4a6234', paint=lambda x, y, z: '8a7450' if near_path(x, y, [(0, -60), (2, -10), (-3, 8), (4, 60)], 2.0) else None)
    path = lambda x, y: near_path(x, y, [(0, -60), (2, -10), (-3, 8), (4, 60)], 4.5)
    for x, y, s in ((-9, -8, 1.0), (10, 0, 1.2), (-11, 14, 1.1), (12, 22, 0.9), (-14, -24, 0.9)):
        rings([((x, y, 0), 3.0 * s, 3.0 * s), ((x, y, 2), 1.8 * s, 1.8 * s), ((x, y, 20 * s), 1.1 * s, 1.1 * s)], mat('5a4030', grain=0.4), 11, False, wave=0.15)
        for dx, dy, dz, r in ((0, 0, 21, 6), (4, 1, 17, 4), (-4, -1, 18, 4.5)):
            rock((x + dx * s, y + dy * s, dz * s), r * s, '3e5e2c', int(x * 7 + dz) % 97, (1, 1, 0.55), 0.18)
    woods(rnd, h, [OAK, BIRCH], 260, lambda x, y: path(x, y) or math.hypot(x, y) < 17, (-70, 70, -40, 80), (0.7, 1.1))
    rocks(rnd, h, 70, (-18, 18, -30, 25), (0.25, 0.9), '4a6a3a', path)
    person((1.2, -8, h(1.2, -8)), '8a3a2a')


def foret_marais(rnd):
    sky('brume')
    h = land('4a523a', lambda x, y: noise(x, y, 2.5) * 0.9)
    water(-0.2, '3a4a34')
    woods(rnd, h, [DEAD], 150, area=(-60, 60, -30, 60))
    woods(rnd, h, [PINE], 260, clearing(26), (-90, 90, -20, 90))
    for k in range(20):
        x, y = -14 + k * 1.45, -10 + math.sin(k * 0.45) * 5
        box((x, y, 0.35), (0.6, 1.1, 0.09), mat('6a5034', grain=0.35), 0.02, (0, 0, math.cos(k * 0.45) * 0.9))
    for _ in range(16):
        x, y = rnd.uniform(-22, 22), rnd.uniform(-16, 24)
        ball((x, y, rnd.uniform(0.5, 2.2)), 0.12, mat('b8ff90', glow=9.0), 2)
        forge.point((x, y, 1.6), 60, 'a8ff80', 0.3)
    person((-3, -11, 0.45), '3a4a3a')


def foret_automne(rnd):
    sky('soir')
    h = land('8a6a34', paint=lambda x, y, z: 'b08050' if near_path(x, y, [(-8, -60), (0, -12), (0, 8)], 2.2) else None)
    path = lambda x, y: near_path(x, y, [(-8, -60), (0, -12), (0, 8)], 4.0) or math.hypot(x, y - 10) < 10
    woods(rnd, h, [OAK_R, BIRCH, OAK_R, PINE], 520, path, (-80, 80, -34, 80))
    for k in range(9):
        a = k * math.tau / 9
        x, y = math.cos(a) * 6, 10 + math.sin(a) * 6
        box((x, y, 1.6), (0.55, 0.35, 1.6 + (k % 3) * 0.4), mat('8a8a84', grain=0.3), 0.18, (0, 0.06 * (k % 3 - 1), a + 1.57))
    crystal((0, 10, 0), 2.6, '8fe3d6')
    forge.point((0, 8, 2.5), 700, '8fe3d6', 0.5)
    person((-1, -1, h(-1, -1)), '2a4a7a')


# 45 : champs et ferme ----------------------------------------------------

def stalks(rnd, x0, x1, y0, y1, color, high, step=0.55):
    key = ('epi', color, high)

    def make():
        for dx, dy in ((0, 0), (0.18, 0.1), (-0.14, 0.14), (0.05, -0.17)):
            tube((dx, dy, 0), (dx * 1.6, dy * 1.6, high), 0.025, 0.02, mat(color), 5, False)
            ball((dx * 1.6, dy * 1.6, high), (0.05, 0.05, 0.17), mat(color), 1)
    for i in range(int((x1 - x0) / step)):
        for j in range(int((y1 - y0) / step)):
            stamp(key, make, (x0 + i * step + rnd.uniform(-0.15, 0.15), y0 + j * step + rnd.uniform(-0.15, 0.15), 0), rnd.uniform(0, 6), rnd.uniform(0.85, 1.1))


def barn(at, turn, wall, roof_color, kind='gable'):
    stamp_house(at, turn, w=8.0, d=5.6, wall_h=3.4, style='plank', wall=wall, roof_color=roof_color, roof_kind=kind)


def ferme_ble(rnd):
    sky('soir')
    h = land('8a7a40', lambda x, y: 0.0 if math.hypot(x, y) < 40 else noise(x, y) * (math.hypot(x, y) - 40) * 0.05)
    stalks(rnd, -26, -3, -22, 6, 'd8b048', 1.6)
    stalks(rnd, 4, 27, -22, 6, 'd8b048', 1.6)
    barn((-7, 15, 0), 0.2, '8a3a2a', '4a3a30')
    stamp_house((8, 17, 0), -0.25, style='timber', wall='e0d4b8', roof_color='8a4a30', floors=2)
    for x, y in ((14, 12), (-15, 13), (2, 21)):
        rings([((x, y, 0), 1.3, 1.3), ((x, y, 0.9), 1.4, 1.4), ((x, y, 2.4), 0.1, 0.1)], mat('d0a848', grain=0.45), 14, False, wave=0.06)
    person((0, -12, 0), '8a3a2a')
    woods(rnd, h, [OAK_R], 200, area=(-80, 80, 28, 80))


def ferme_verger(rnd):
    sky('jour')
    h = land('6a8a44', lambda x, y: 0.0 if math.hypot(x, y) < 36 else noise(x, y) * 1.5)
    apple = ('pommier', lambda: (oak('4e7a34'), [ball((math.cos(k * 2.4) * 1.6, math.sin(k * 2.4) * 1.6, 2.8 + k % 4 * 0.4), 0.17, mat('c8302a'), 2) for k in range(16)]))
    for i in range(6):
        for j in range(4):
            stamp(apple[0], apple[1], (-24 + i * 5.2 + (i > 2) * 17, -20 + j * 6.5, 0), i + j, 0.9)
    stamp_house((0, 12, 0), 0, style='stone', wall='b4aa98', roof_color='3a5a7a', floors=2, w=6.5)
    barn((-12, 16, 0), 0.4, '9a7a56', 'b49a58', 'hip')
    fence([(-5, -22), (-5, 5), (-2, 7)], 0.0)
    fence([(5, -22), (5, 5), (2, 7)], 0.0)
    box((0, -18, 0.02), (2.4, 24, 0.02), mat('a89068'), 0.01)
    for x, y in ((-2, -8), (3, -1), (8, 6)):
        person((x, y, 0), '4a6a3a')
    woods(rnd, h, [OAK, BIRCH], 240, area=(-80, 80, 24, 80))


def ferme_pature(rnd):
    sky('brume')
    h = land('6a7a50', lambda x, y: noise(x, y, 0.8) * 1.4)
    for pts in ([(-24, -16), (-4, -14), (-2, 4), (-22, 6), (-24, -16)], [(4, -16), (24, -12), (22, 8), (4, 6), (4, -16)]):
        fence(pts, h)

    def sheep():
        rock((0, 0, 0.75), 0.6, 'e8e4d8', 5, (1.35, 0.9, 0.85), 0.1)
        ball((0.85, 0, 1.0), (0.26, 0.2, 0.22), mat('2a2624'), 2)
        for x in (-0.45, 0.45):
            for y in (-0.25, 0.25):
                tube((x, y, 0), (x, y, 0.5), 0.07, 0.07, mat('2a2624'), 6)
    for _ in range(26):
        x, y = rnd.uniform(-20, -6), rnd.uniform(-12, 3)
        stamp('mouton', sheep, (x, y, h(x, y)), rnd.uniform(0, 6))
    stalks(rnd, 7, 21, -12, 4, '7a9a40', 0.7, 0.8)
    for x, y, t in ((-6, 14, 0.3), (8, 16, -0.2)):
        stamp_house((x, y, h(x, y)), t, style='log', wall='6a4a30', roof_color='4a5a34', roof_kind='turf', w=7.0)
    person((-2, -9, h(-2, -9)), 'a8842a')
    woods(rnd, h, [PINE], 320, area=(-90, 90, 22, 90))


# 46 : rivière et pont ----------------------------------------------------

def river_land(grass, sea):
    mid = lambda y: math.sin(y * 0.07) * 7
    h = land(grass, lambda x, y: noise(x, y) * 0.4 - max(0, 1 - ((x - mid(y)) / 8) ** 2) * 3.2,
             lambda x, y, z: '8a8068' if abs(x - mid(y)) < 8.2 else None)
    water(-1.2, sea)
    return h, lambda x, y: abs(x - mid(y)) < 10


def riviere_pierre(rnd):
    sky('jour')
    h, wet = river_land('5e7e40', '2a7090')
    for k in range(-6, 7):
        x, z = k * 1.55, 2.4 - (k / 6) ** 2 * 2.0
        box((x, 0, z), (0.85, 2.0, 0.3), mat('a8a298', grain=0.3), 0.06)
        for y in (-2.1, 2.1):
            box((x, y, z + 0.75), (0.8, 0.22, 0.5), mat('98928a', grain=0.3), 0.08)
    for x in (-4.6, 4.6):
        box((x, 0, -0.4), (0.9, 2.2, 1.9), mat('8a867e', grain=0.3), 0.2)
    tower((-13, 4, 0), 2.0, 7, 'b0a898', '7a3a2a', banner='2a4a7a')
    rocks(rnd, h, 30, (-12, 12, -35, 30), (0.4, 1.3), '6a6e68', lambda x, y: abs(y) < 5)
    person((0, 0, 2.7), '8a3a2a')
    woods(rnd, h, [OAK, BIRCH], 420, lambda x, y: wet(x, y) or math.hypot(x, y) < 16)


def riviere_cascade(rnd):
    sky('brume')
    h, wet = river_land('4e6a4a', '3a7a80')
    for x in range(-40, 41, 6):
        rock((x, 24, 2 if abs(x - 7) < 5 else 4), 5.5 if abs(x - 7) < 5 else 7, '5a6466', x + 77, (0.8, 0.7, 1.4), 0.2)
    for k in range(9):
        x = 3.8 + k * 0.85
        tube((x, 19.5, 11), (x + rnd.uniform(-0.3, 0.3), 15.5, -1), 0.42, 0.55, mat('e8f6fa', 0.25, glow=0.35), 8)
    for _ in range(60):
        rock((rnd.uniform(1, 14), rnd.uniform(12, 17), -1), rnd.uniform(0.3, 0.9), 'e8f4f6', rnd.randint(0, 999), (1, 1, 0.5))
    for k in range(20):
        x = -10 + k * 1.05
        z = 1.2 - math.sin(k / 19 * math.pi) * 1.4
        box((x, -6, z), (0.42, 1.2, 0.07), mat('7a5a3a', grain=0.35), 0.02)
        for y in (-7.2, -4.8):
            tube((x, y, z + 1.1), (x + 1.05, y, 1.2 - math.sin((k + 1) / 19 * math.pi) * 1.4 + 1.1), 0.05, 0.05, mat('b7a985'), 5)
            tube((x, y, z), (x, y, z + 1.1), 0.03, 0.03, mat('b7a985'), 4)
    person((-0.5, -6, -0.1), '2a4a7a')
    woods(rnd, h, [PINE], 420, lambda x, y: wet(x, y) or (math.hypot(x, y) < 14) or 16 < y < 32)


def riviere_gel(rnd):
    sky('jour')
    h = land('e4ecf0', lambda x, y: noise(x, y) * 0.4 - max(0, 1 - ((x - math.sin(y * 0.07) * 7) / 9) ** 2) * 2.4)
    water(-1.0, '9ac8d8')
    wet = lambda x, y: abs(x - math.sin(y * 0.07) * 7) < 10
    for k in range(-9, 10):
        box((k * 1.1, 0, 0.55), (0.52, 1.9, 0.14), mat('6a4a32', grain=0.35), 0.03)
    for x in range(-9, 10, 3):
        for y in (-1.9, 1.9):
            tube((x, y, -1.6), (x, y, 2.0), 0.16, 0.14, mat('5a3e28'), 8)
    for y in (-1.9, 1.9):
        tube((-9.6, y, 1.7), (9.6, y, 1.7), 0.09, 0.09, mat('5a3e28'), 6)
        lamp((10.4, y, 0.3), power=300)
    for _ in range(40):
        y = rnd.uniform(-30, 30)
        x = math.sin(y * 0.07) * 7 + rnd.uniform(-4, 4)
        if abs(y) > 4:
            rock((x, y, -0.95), rnd.uniform(0.5, 1.6), 'f0f8fa', rnd.randint(0, 999), (1, 1, 0.16))
    person((-1, 0, 0.7), '8a3a2a')
    woods(rnd, h, [PINE_S], 420, lambda x, y: wet(x, y) or math.hypot(x, y) < 14)


# 47 : montagne et sommet du dragon --------------------------------------

def peak_land(base, high, peak=None, rim=None):
    def h(x, y):
        r = math.hypot(x, y - 14)
        z = max(0, 1 - r / 42) ** 1.4 * 30
        z += noise(x, y, 2.2) * min(r, 30) * 0.07
        return min(z, high) if rim is None or r > 6 else min(z, high) - rim
    ground(h, base, n=180, paint=(lambda x, y, z: peak if z > high - 9 else None) if peak else None)
    return h


def mont_neige(rnd):
    sky('jour')
    h = peak_land('6a7266', 24, 'eef4f8')
    for k in range(70):
        a = k * 0.23
        r = 33 - k * 0.35
        x, y = math.cos(a - 1.6) * r, 14 + math.sin(a - 1.6) * r
        box((x, y, h(x, y) + 0.15), (0.8, 0.8, 0.12), mat('c8b48c'), 0.05, (0, 0, a))
    crystal((0, 14, h(0, 14) - 0.5), 4.0, '8fd8f0')
    rocks(rnd, h, 60, (-30, 30, -12, 40), (0.6, 2.2), '7a808a', clearing(8, 0, 14))
    woods(rnd, h, [PINE_S], 300, lambda x, y: math.hypot(x, y - 14) < 30)
    person((0, -22, h(0, -22)), '8a3a2a')


def mont_volcan(rnd):
    sky('soir')
    h = peak_land('3a3234', 26, None, 6)
    cone((0, 14, 19.6), (0, 14, 20.4), 6.2, mat('ff5a10', glow=5.0), 24)
    forge.point((0, 14, 26), 9000, 'ff6a20', 2.0)
    for a in (-2.0, -1.2, -0.5):
        pts = [(math.cos(a + 0.12 * math.sin(k * 1.7)) * (6 + k * 3.6), 14 + math.sin(a + 0.12 * math.sin(k * 1.7)) * (6 + k * 3.6)) for k in range(9)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            tube((ax, ay, h(ax, ay) + 0.3), (bx, by, h(bx, by) + 0.3), 0.5, 0.5, mat('ff6a10', glow=4.0), 8)
    rocks(rnd, h, 110, (-32, 32, -16, 44), (0.6, 2.8), '262024', clearing(9, 0, 14), (0.8, 0.8, 1.5))
    woods(rnd, h, [DEAD], 130, lambda x, y: math.hypot(x, y - 14) < 27)
    person((0, -22, h(0, -22)), '8a3a2a')


def mont_aiguilles(rnd):
    sky('nuit')
    h = land('4a5262', lambda x, y: noise(x, y) * 1.2)
    for x, y, r, hh in ((0, 18, 6, 22), (-13, 12, 4, 15), (12, 14, 4.5, 17), (-7, 30, 5, 18), (9, 32, 4, 14), (-22, 24, 4, 12), (23, 26, 5, 13)):
        rings([((x, y, -1), r * 1.3, r * 1.3), ((x, y, hh * 0.5), r * 0.75, r * 0.8), ((x, y, hh), r * 0.5, r * 0.5)], mat('6a7084', grain=0.35), 9, False, wave=0.22)
    rings([((0, 18, 22), 5.5, 5.5), ((0, 18, 23), 6.5, 6.5)], mat('5a4a34', grain=0.5), 18, False, wave=0.2)
    for dx, dy in ((-1.5, 0), (1.2, -1), (0.3, 1.4)):
        ball((dx, 18 + dy, 23.8), (0.9, 0.9, 1.2), mat('8fe3d6', 0.2, glow=2.0), 3)
    forge.point((0, 16, 27), 2500, '8fe3d6', 1.0)
    for k in range(30):
        box((-12 + k * 0.45, 2 + k * 0.42, 0.4 + k * 0.33), (1.3, 0.3, 0.12), mat('9a94a0', grain=0.3), 0.04, (0, 0, -0.8))
    for x, y in ((-12, 0), (-6, -3), (7, 2), (14, -4)):
        crystal((x, y, h(x, y)), 2.2, '8fe3d6', seed=x + 20)
    woods(rnd, h, [PINE_S], 200, clearing(30, 0, 14))
    person((-9, -5, h(-9, -5)), 'a8842a')


# 48 : grottes ------------------------------------------------------------

def cave(rnd, stone, floor):
    """Salle en coupe : parois sur trois côtés, ouverte vers la caméra."""
    sky('grotte')
    h = land(floor, lambda x, y: noise(x, y, 2) * 0.35)
    for k in range(46):
        a = -0.25 + k / 45 * (math.pi + 0.5)
        x, y = math.cos(a) * 19, 4 + math.sin(a) * 15
        rock((x, y, 3), rnd.uniform(3.5, 5.0), stone, k + 1, (0.9, 0.9, 1.7), 0.22)
    for _ in range(26):
        x, y = rnd.uniform(-14, 14), rnd.uniform(4, 17)
        cone((x, y, 0), (x, y, rnd.uniform(1.0, 3.5)), rnd.uniform(0.3, 0.8), mat(stone, grain=0.3), 8, smooth=False)
    forge.world('3a4a60', 1.0)
    forge.sun((-0.2, -0.8, 0.55), 2.2, 'a8b8d0', 10)
    return h


def grotte_cristaux(rnd):
    cave(rnd, '3a4456', '2a3038')
    for i, (x, y, s) in enumerate(((-12, 8, 3.5), (-6, 14, 2.5), (4, 13, 4.5), (13, 7, 3.0), (-14, -1, 2.0), (14, -2, 2.2), (0, 5, 1.4))):
        c = '50d8ff' if i % 2 == 0 else 'b070ff'
        crystal((x, y, 0), s, c, seed=i + 1)
        forge.point((x, y - 1.2, s * 0.8), 260, c, 0.6)
    water(-0.12, '103048', 60)
    person((-2, -4, 0.3), 'a8842a')


def grotte_mine(rnd):
    cave(rnd, '4a3a2c', '3a3026')
    for y in (2, 9):
        for x in (-7, 0, 7):
            tube((x, y, 0), (x, y, 4.6), 0.25, 0.22, mat('6a4a2c', grain=0.4), 8)
        tube((-7.6, y, 4.6), (7.6, y, 4.6), 0.24, 0.24, mat('6a4a2c', grain=0.4), 8)
        for x in (-3.5, 3.5):
            lamp((x, y, 0), 'ffa030', 350)
    for k in range(34):
        y = -14 + k * 0.8
        box((2.0, y, 0.2), (1.0, 0.14, 0.06), mat('4a3420'), 0.01)
    for x in (1.3, 2.7):
        tube((x, -14, 0.32), (x, 13, 0.32), 0.07, 0.07, mat('8a8a92', 0.3, 0.8), 6)
    box((2.0, -2, 1.0), (0.9, 1.3, 0.55), mat('5a4030', grain=0.3), 0.08)
    for _ in range(30):
        ball((2 + rnd.uniform(-0.7, 0.7), -2 + rnd.uniform(-1.1, 1.1), 1.65), 0.25, mat('f0c040', 0.3, 0.9, 0.4), 1)
    for x in (1.2, 2.8):
        for y in (-3, -1):
            ball((x, y, 0.55), (0.12, 0.35, 0.35), mat('2a2a2e', 0.4, 0.7), 2)
    fire((-10, -1, 0), power=500)
    person((-4, -3, 0.2), '8a3a2a')


def grotte_temple(rnd):
    cave(rnd, '34463e', '2e3832')
    for x in (-9, -4.5, 4.5, 9):
        for y in (0, 7):
            hh = 2.5 if (x, y) == (9, 0) else 6.0
            rings([((x, y, 0), 0.9, 0.9), ((x, y, 0.5), 0.6, 0.6), ((x, y, hh), 0.55, 0.55), ((x, y, hh + 0.4), 0.85, 0.85)], mat('8a9688', grain=0.4), 10, False)
    for k in range(5):
        box((0, 11 + k * 0.5, 0.2 + k * 0.3), (4.5 - k * 0.6, 3.5 - k * 0.6, 0.18), mat('7a867a', grain=0.35), 0.05)
    crystal((0, 13.5, 1.7), 2.8, '60ffb0', 4.0)
    forge.point((0, 10, 5), 1100, '60ffb0', 0.8)
    for x in (-3, 3):
        fire((x, 7, 0.1), power=420, big=0.9)
    water(-0.14, '123828', 60)
    person((0, -3, 0.3), '2a4a7a')


# 49 : repaires des boss --------------------------------------------------

def antre_os(rnd):
    sky('brume')
    h = land('5a5244', paint=lambda x, y, z: '7a6a50' if math.hypot(x, y) < 15 else None)
    bone = mat('e4dcc4', 0.7)
    for k in range(7):
        y = -6 + k * 3.0
        for sx in (-1, 1):
            rings([((sx * 6.5, y, 0), 0.45, 0.45), ((sx * 6.0, y, 4.5), 0.34, 0.34), ((sx * 3.5, y, 6.8), 0.2, 0.2), ((sx * 0.6, y, 7.4), 0.12, 0.12)], bone, 8)
    tube((0, -6.5, 7.4), (0, 12.5, 7.4), 0.45, 0.45, bone, 10)
    ball((0, 15, 3.0), (3.0, 3.6, 2.6), bone, 3)
    for sx in (-1, 1):
        ball((sx * 1.2, 11.8, 3.6), 0.6, mat('100c08'), 3)
        cone((sx * 2.0, 14, 4.5), (sx * 6.0, 12, 8.5), 0.9, bone, 10)
    for _ in range(70):
        x, y = rnd.uniform(-13, 13), rnd.uniform(-13, 10)
        a = rnd.uniform(0, 3.1)
        tube((x, y, h(x, y) + 0.1), (x + math.cos(a) * 1.1, y + math.sin(a) * 1.1, h(x, y) + 0.15), 0.09, 0.09, bone, 6)
    fire((0, 2, 0.1), power=800, big=1.5)
    rocks(rnd, h, 60, (-30, 30, -10, 34), (1.0, 3.5), '4a463e', clearing(15), (1, 1, 1.6))
    woods(rnd, h, [DEAD], 240, clearing(24))
    person((0, -13, h(0, -13)), '8a3a2a')


def antre_arene(rnd):
    sky('soir')
    h = land('5a6038', paint=lambda x, y, z: 'a89878' if math.hypot(x, y) < 17 else None)
    for k in range(20):
        a = k * math.tau / 20
        if abs(a - math.tau * 0.75) < 0.35:
            continue
        x, y = math.cos(a) * 18, math.sin(a) * 18
        hh = 7 if k % 4 else 4
        box((x, y, hh / 2), (1.0, 0.8, hh / 2), mat('9a948a', grain=0.35), 0.15, (0, 0, a + 1.57))
        if k % 4 and (k + 1) % 4:
            b = a + math.tau / 20
            tube((x, y, 7.2), (math.cos(b) * 18, math.sin(b) * 18, 7.2), 0.75, 0.75, mat('8a847a', grain=0.35), 6)
    for k in range(3):
        rings([((0, 0, k * 0.22), 6 - k * 1.6, 6 - k * 1.6), ((0, 0, k * 0.22 + 0.22), 6 - k * 1.6, 6 - k * 1.6)], mat('807a70', grain=0.4), 24, False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            fire((sx * 9, sy * 9, 0.1), power=600, big=1.2)
    tower((0, 27, 0), 3.0, 12, '8a847a', '5a2a24', top='flat', banner='8e1420')
    person((0, -11, 0.2), '2a4a7a')
    woods(rnd, h, [OAK_R, PINE], 320, clearing(30))


def antre_sorcier(rnd):
    sky('nuit')
    h = land('2e3a3a', lambda x, y: noise(x, y) * 0.5)
    water(-0.35, '241a48')
    tower((0, 14, 0), 4.0, 18, '6a627a', '3a2458', banner='7a30a0')
    for k in range(40):
        a = k * 0.42
        box((math.cos(a) * 5.0, 14 + math.sin(a) * 5.0, 0.6 + k * 0.42), (0.8, 0.45, 0.1), mat('7a728a', grain=0.3), 0.03, (0, 0, a))
    for k in range(6):
        a = k * math.tau / 6
        x, y = math.cos(a) * 9, math.sin(a) * 7 - 2
        box((x, y, 2.0), (0.5, 0.35, 2.0), mat('6a6a7a', grain=0.35), 0.15, (0, 0, a))
        crystal((x, y, 4.2), 1.1, 'c060ff', seed=k + 1)
        forge.point((x, y - 0.6, 4.6), 180, 'c060ff', 0.3)
    rings([((0, -2, 0.5), 4.0, 3.2), ((0, -2, 0.56), 4.0, 3.2)], mat('b050ff', glow=1.6), 36, False)
    rings([((0, -2, 0.56), 3.4, 2.7), ((0, -2, 0.6), 3.4, 2.7)], mat('241c34'), 36, False)
    person((0, -12, h(0, -12) + 0.2), '8a3a2a')
    woods(rnd, h, [DEAD, PINE], 320, clearing(22, 0, 6))


# 50 : lieux isolés -------------------------------------------------------

def iso_chapelle(rnd):
    sky('brume')
    h = land('6a7a56', lambda x, y: max(0, 1 - math.hypot(x, y - 6) / 26) * 5 + noise(x, y) * 0.3)
    church((0, 8, h(0, 6) - 0.3), 0, 'b0aca2', '34505e', lit=True)
    for i in range(6):
        for j in range(3):
            x, y = -11 + i * 1.6 + (i > 2) * 12, -1 + j * 2.4
            box((x, y, h(x, y) + 0.5), (0.32, 0.1, 0.55), mat('8a8a86', grain=0.3), 0.14, (0.05 * (j - 1), 0.04 * (i % 3 - 1), 0))
    fence([(-14, -4), (-2, -5)], h, '3a3a3e')
    fence([(2, -5), (14, -4)], h, '3a3a3e')
    lamp((-2, -5, h(-2, -5)), power=250)
    lamp((2, -5, h(2, -5)), power=250)
    person((0, -10, h(0, -10)), '2a4a7a')
    woods(rnd, h, [PINE, DEAD], 300, clearing(20))


def iso_scierie(rnd):
    sky('jour')
    h = land('5a7040', lambda x, y: noise(x, y) * 0.3, lambda x, y, z: 'a08458' if math.hypot(x, y) < 17 else None)
    stamp_house((-7, 8, 0), 0.25, style='plank', wall='9a7048', roof_color='5a3a2a', w=9.0, d=6.0, wall_h=3.2)
    for (px, py), layers in (((7, 2), 3), ((10, 10), 4), ((-14, -4), 3)):
        for k in range(layers):
            for i in range(layers - k):
                z = 0.5 + k * 0.82
                x = px + i * 0.95 + k * 0.47
                tube((x, py - 2.6, z), (x, py + 2.6, z), 0.46, 0.46, mat('7a5232', grain=0.4), 10)
                for y in (py - 2.62, py + 2.62):
                    ball((x, y, z), (0.38, 0.04, 0.38), mat('d0a870', grain=0.3), 2)
    rings([((0.7, -1, 1.1), 1.2, 0.08), ((0.8, -1, 1.1), 1.2, 0.08)], mat('b0b4bc', 0.3, 0.9), 24)
    ball((0.75, -1, 1.2), (0.06, 1.1, 1.1), mat('b0b4bc', 0.3, 0.9), 3)
    box((0, -1, 0.7), (2.6, 0.8, 0.1), mat('6a4a2c', grain=0.4), 0.02)
    for _ in range(40):
        a, r = rnd.uniform(0, 6.3), rnd.uniform(17, 30)
        x, y = math.cos(a) * r, math.sin(a) * r
        rings([((x, y, -0.2), 0.55, 0.55), ((x, y, 0.55), 0.42, 0.42)], mat('6a4a30', grain=0.4), 9)
        ball((x, y, 0.56), (0.4, 0.4, 0.03), mat('d0a870'), 2)
    person((3, -5, 0.2), '8a3a2a')
    woods(rnd, h, [PINE, BIRCH], 380, clearing(27))


def iso_chalet(rnd):
    sky('nuit')
    h = land('dce6ee', lambda x, y: noise(x, y) * 0.6 if math.hypot(x, y) > 9 else 0.0)
    stamp_house((0, 6, 0), 0.0, style='log', wall='6a4228', roof_color='e8f0f6', roof_kind='steep', w=7.5, d=5.5, wall_h=3.0, lit=True)
    for x in (-1.5, 2.0):
        forge.point((x, 1.6, 1.8), 320, 'ffb050', 0.5)
    fire((6, -1, 0), power=700)
    for k in range(3):
        box((6 + (k - 1) * 2.0, -2.8 + abs(k - 1) * 1.2, 0.3), (0.7, 0.22, 0.2), mat('5a3a24', grain=0.4), 0.1)
    water(-2.0)
    fence([(-9, -3), (-3, -4)], 0.0)
    lamp((-2.6, -4, 0), power=250)
    person((4, -2.5, 0), '8a3a2a')
    woods(rnd, h, [PINE_S], 380, clearing(17))


GROUND_WIDE = ((5, -22, 4.5), (-1, 3, 3), 28)
CAVE = (((24, -36, 27), (0, 5, 1), 36), ((3, -20, 4.5), (-1, 7, 2.5), 26))


def views(wide=WIDE, near=GROUND_WIDE):
    return [wide, near]


ZONES = [
    ('plage', 'La plage de départ', [
        ('La crique aux palmiers', plage_tropicale, views(((30, -48, 30), (0, 3, 1), 36), ((-19, -8, 4), (6, 2, 1.5), 28))),
        ('La côte des épaves', plage_epaves, views(((30, -48, 28), (0, -1, 1), 36), ((4, -26, 5), (-3, -2, 3), 28))),
        ('Les falaises au couchant', plage_falaises, views(((28, -52, 30), (0, 2, 2), 36), ((-12, -14, 4), (4, 6, 3), 28))),
    ]),
    ('foret', 'La forêt', [
        ('Les arbres géants', foret_geants, views(((42, -62, 40), (0, 4, 7), 36), ((2, -24, 3), (-1, 4, 7), 24))),
        ('Le marais aux lucioles', foret_marais, views(((28, -42, 26), (0, 3, 0), 36), ((-12, -20, 3.5), (0, 0, 1), 28))),
        ('Le cercle des pierres levées', foret_automne, views(((28, -40, 30), (0, 8, 1), 36), ((-3, -12, 4), (0, 10, 2), 30))),
    ]),
    ('ferme', 'Les champs et la ferme', [
        ('La mer de blé', ferme_ble, views(((34, -50, 30), (0, -1, 1), 36), ((1, -26, 3.2), (-1, 8, 2), 28))),
        ('Le grand verger', ferme_verger, views(((32, -50, 32), (0, -2, 1), 36), ((1, -27, 4), (0, 8, 2.5), 28))),
        ('Les pâturages du nord', ferme_pature, views(((32, -48, 30), (0, 0, 0), 36), ((-1, -25, 5), (-3, 8, 1.5), 28))),
    ]),
    ('riviere', 'La rivière et ses ponts', [
        ('Le vieux pont de pierre', riviere_pierre, views(((28, -38, 26), (0, 0, 0), 36), ((9, -11, 3.5), (-3, 1, 2), 26))),
        ('La cascade et le pont de cordes', riviere_cascade, views(((24, -42, 26), (0, 6, 1), 36), ((-9, -21, 4), (4, 8, 3), 28))),
        ('La rivière gelée', riviere_gel, views(((28, -38, 26), (0, 0, 0), 36), ((13, -14, 4), (-2, 1, 0.5), 28))),
    ]),
    ('montagne', 'La montagne du dragon', [
        ('Le pic enneigé', mont_neige, views(((40, -70, 40), (0, 10, 10), 36), ((3, -40, 4), (0, 12, 13), 30))),
        ('Le cratère de feu', mont_volcan, views(((40, -68, 56), (0, 12, 12), 36), ((3, -40, 5), (0, 12, 13), 30))),
        ('Les aiguilles et le nid', mont_aiguilles, views(((44, -62, 40), (0, 16, 11), 36), ((-6, -30, 4), (-1, 16, 13), 28))),
    ]),
    ('grotte', 'Les grottes', [
        ('La caverne des cristaux', grotte_cristaux, list(CAVE)),
        ('La vieille mine', grotte_mine, list(CAVE)),
        ('Le temple enfoui', grotte_temple, list(CAVE)),
    ]),
    ('repaire', 'Les repaires des boss', [
        ('La carcasse du colosse', antre_os, views(((30, -44, 30), (0, 3, 2), 36), ((7, -22, 3.5), (-1, 6, 3.5), 28))),
        ("L'arène des anciens", antre_arene, views(((30, -44, 34), (0, 3, 1), 36), ((3, -24, 4.5), (-1, 6, 3), 28))),
        ('La tour du sorcier', antre_sorcier, views(((34, -46, 30), (0, 6, 6), 36), ((5, -25, 3.5), (-1, 8, 7), 26))),
    ]),
    ('isole', 'Les lieux isolés', [
        ('La chapelle de la colline', iso_chapelle, views(((30, -42, 26), (0, 4, 4), 36), ((5, -20, 3.5), (-1, 6, 6), 28))),
        ('La scierie', iso_scierie, views(((30, -42, 30), (0, 1, 1), 36), ((8, -19, 4.5), (-2, 3, 1.5), 28))),
        ('Le chalet sous la neige', iso_chalet, views(((24, -36, 24), (0, 3, 1), 36), ((5, -13, 3), (0, 3, 2), 26))),
    ]),
]
