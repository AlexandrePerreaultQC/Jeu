"""Personnage paramétrable pour les propositions : une fiche (dict) donne un modèle.
Trois familles de proportions ; la fiche choisit vêtements, coiffe et accessoires."""
import math, random
from mathutils import Vector
from forge import mat, ball, box, tube, cone, rings, slab

# h : taille, hd : tête, hand : mains, w : carrure, leg : part des jambes, limb : épaisseur
BUILDS = {
    'rustique': dict(h=1.75, hd=1.05, hand=1.05, w=1.0, leg=0.47, limb=1.0),
    'conte': dict(h=1.48, hd=1.5, hand=1.6, w=1.24, leg=0.38, limb=1.35),
    'nordique': dict(h=1.88, hd=0.94, hand=1.0, w=0.98, leg=0.51, limb=0.95),
}
IRON, STEEL, GOLD, WOOD, LEATHER, BONE, FUR = '5d646c', 'aab4bd', 'd9a93e', '6e4a2b', '5a3a24', 'e3d9c2', 'cfc6b4'


def iron(c=IRON):
    return mat(c, 0.42, 0.85, grain=0.08)


class Body:
    def __init__(s, d):
        b = dict(BUILDS[d.get('build', 'rustique')])
        b.update(d.get('adjust', {}))
        s.d = d
        s.H, s.w, s.limb = b['h'], b['w'] * d.get('fat', 1.0) ** 0.5, b['limb']
        s.hr = 0.125 * b['hd']
        s.hand = 0.052 * b['hand']
        s.hip = s.H * b['leg']
        s.neck = s.H - s.hr * 2.05
        s.T = s.neck - s.hip
        s.head = Vector((0, 0, s.H - s.hr * 1.02))
        s.sw = 0.215 * s.w          # demi-largeur d'épaules
        s.belly = d.get('fat', 1.0)
        s.lean = d.get('stoop', 0.0)
        s.skin = mat(d.get('skin', 'd8a07c'), 0.7, grain=0.06)
        s.cloth = mat(d.get('cloth', '6b7f5a'))
        s.cloth2 = mat(d.get('cloth2', '4a3f33'))
        s.trim = mat(d.get('trim', 'c8b58a'))
        s.legs_m = mat(d.get('pants', '4a4038'))
        s.boot_m = mat(d.get('boots', LEATHER), 0.6)
        s.hands = {}

    def z(s, t):
        return s.hip + s.T * t


def legs(s):
    r = 0.075 * s.limb * s.w ** 0.5
    for sx in (-1, 1):
        x = sx * 0.11 * s.w
        knee = (x * 1.05, -0.01, s.hip * 0.53)
        ankle = (x * 1.12, 0, 0.09)
        tube((x, 0, s.hip + 0.02), knee, r * 1.18, r * 0.82, s.legs_m)
        tube(knee, ankle, r * 0.85, r * 0.6, s.legs_m)
        tube((ankle[0], 0, s.hip * 0.34), ankle, r * 0.95, r * 0.82, s.boot_m)
        ball((ankle[0], -0.05 * s.limb, 0.055), (r * 0.95, r * 1.7, 0.058 * s.limb), s.boot_m)
        if s.d.get('greaves'):
            tube(knee, (ankle[0], 0, 0.16), r * 1.02, r * 0.75, iron(s.d['greaves']))
            ball((knee[0], -r * 0.6, knee[2]), r * 0.75, iron(s.d['greaves']))
        if s.d.get('wraps'):
            for k in range(5):
                zz = 0.13 + k * s.hip * 0.07
                tube((x * 1.1, 0, zz), (x * 1.1, 0, zz + 0.025), r * 0.9, r * 0.9, mat(s.d['wraps']), caps=False)


def torso(s):
    d, w, b = s.d, s.sw, s.belly
    lean = s.lean
    pts = [(s.z(0.0), w * 0.82 * b, 0.115 * s.w * b, 0), (s.z(0.3), w * 0.72 * b, 0.11 * s.w * b * 1.15, lean * 0.02),
           (s.z(0.62), w * 0.9, 0.13 * s.w, lean * 0.05), (s.z(0.86), w, 0.12 * s.w, lean * 0.07), (s.z(1.0), w * 0.55, 0.075 * s.w, lean * 0.08)]
    rings([((0, -y, z), rx, ry) for z, rx, ry, y in pts], s.cloth, 18)
    tube((0, -lean * 0.08, s.neck - 0.02), (0, -lean * 0.09, s.neck + s.hr * 0.5), 0.05 * s.w, 0.045 * s.w, s.skin)
    skirt = d.get('skirt', 0.22)  # longueur sous la ceinture : 0 aucune, 1 jusqu'aux pieds
    if skirt:
        low = s.hip * (1 - skirt) + 0.03
        flare = w * (0.95 + skirt * 0.55) * b
        rings([((0, 0, low), flare, flare * 0.68), ((0, 0, (low + s.hip) / 2), (flare + w * 0.85 * b) / 2, 0.135 * s.w * b),
               ((0, 0, s.z(0.14)), w * 0.79 * b, 0.122 * s.w * b)], s.cloth, 24, wave=0.06)
        if d.get('hem'):
            rings([((0, 0, low - 0.004), flare * 1.015, flare * 0.69), ((0, 0, low + 0.05), flare * 0.985, flare * 0.67)], s.trim, 24, wave=0.06)
    belt = d.get('belt', LEATHER)
    if belt:
        rr = max(w * 0.76 * b, w * 0.8 * b)
        rings([((0, 0, s.z(0.1)), rr * 1.04, 0.128 * s.w * b), ((0, 0, s.z(0.19)), rr * 1.02, 0.129 * s.w * b * 1.05)], mat(belt, 0.55), 18)
        box((0, -0.132 * s.w * b * 1.05, s.z(0.145)), (0.035, 0.012, 0.035), iron(d.get('buckle', GOLD)))


def front(s, t):
    """Profondeur de la poitrine à la hauteur t."""
    return -(0.122 * s.w * (s.belly if t < 0.45 else 1.0) * 1.12) - s.lean * 0.05 * t


def panel(s, color, t0, t1, w0, w1, lift=0.012, metal=False, back=False):
    """Pièce d'étoffe ou de métal plaquée devant (ou derrière) le corps, de t0 à t1."""
    m = iron(color) if metal else mat(color)
    rows = []
    for k in range(6):
        t = t0 + (t1 - t0) * k / 5
        half = w0 + (w1 - w0) * k / 5
        y = front(s, max(t, 0.0)) - lift - (0.02 if t < 0 else 0)
        z = s.z(t) if t >= 0 else s.hip + s.hip * t
        rows.append([(x * half, (y + abs(x) ** 2 * 0.05) * (-1 if back else 1), z) for x in (-1, -0.5, 0, 0.5, 1)])
    from forge import obj
    vs = [p for r in rows for p in r]
    fs = [(r * 5 + i, r * 5 + i + 1, (r + 1) * 5 + i + 1, (r + 1) * 5 + i) for r in range(5) for i in range(4)]
    ob = obj(vs, fs, m)
    md = ob.modifiers.new('s', 'SOLIDIFY')
    md.thickness, md.offset = 0.014, 0
    return ob


def armor(s):
    kind = s.d.get('armor')
    if not kind:
        return
    c = s.d.get('armor_color', IRON)
    m = mat(c, 0.6) if kind == 'leather' else iron(c)
    w = s.sw
    rings([((0, 0, s.z(0.2)), w * 0.84 * s.belly, 0.135 * s.w), ((0, 0, s.z(0.62)), w * 0.98, 0.152 * s.w),
           ((0, 0, s.z(0.86)), w * 1.04, 0.138 * s.w), ((0, 0, s.z(0.96)), w * 0.7, 0.1 * s.w)], m, 18)
    if kind == 'mail':
        for k in range(9):
            zz = s.z(0.2 + k * 0.08)
            rings([((0, 0, zz), w * (0.87 + 0.018 * k), 0.142 * s.w), ((0, 0, zz + 0.012), w * (0.87 + 0.018 * k), 0.142 * s.w)], iron('8d969f'), 24)
    if kind == 'leather':
        for k in (0.35, 0.55, 0.75):
            for x in (-0.09, 0, 0.09):
                ball((x * s.w, -0.152 * s.w, s.z(k)), 0.014, iron(STEEL), 2)
    for sx in (-1, 1):
        if s.d.get('pauldrons', True):
            size = s.d.get('pauldron_size', 1.0)
            for k in range(3 if kind == 'plate' else 1):
                ball((sx * (w * 1.02 + k * 0.035), 0, s.z(0.9) - k * 0.055), (0.095 * size * s.w, 0.105 * size * s.w, 0.06 * size), m)
            if s.d.get('spikes'):
                cone((sx * w * 1.05, 0, s.z(0.94)), (sx * (w * 1.05 + 0.1), 0, s.z(0.94) + 0.14), 0.035, iron(STEEL))
    if kind == 'plate':
        box((0, -0.155 * s.w, s.z(0.55)), (0.012, 0.012, s.T * 0.28), iron(s.d.get('ridge', STEEL)))


def arms(s):
    d = s.d
    r = 0.052 * s.limb * s.w ** 0.5
    pose = d.get('pose', {})
    sleeve = mat(d['sleeves']) if d.get('sleeves') else s.cloth
    for side, sx in (('l', -1), ('r', 1)):
        sh = Vector((sx * s.sw * 0.98, -s.lean * 0.07, s.z(0.86)))
        kind = pose.get(side, 'down')
        L = s.T * 0.62
        if kind == 'down':
            el = sh + Vector((sx * 0.1, 0.01, -L))
            hd = el + Vector((sx * 0.035, -0.06, -L * 0.92))
        elif kind == 'hold':   # avant-bras levé vers l'avant
            el = sh + Vector((sx * 0.13, -0.02, -L * 0.9))
            hd = el + Vector((sx * 0.02, -L * 0.85, L * 0.15))
        elif kind == 'up':     # main à hauteur d'épaule
            el = sh + Vector((sx * L * 0.85, -0.02, -L * 0.5))
            hd = el + Vector((sx * 0.02, -0.08, L * 0.85))
        else:                  # 'chest' : main devant la poitrine
            el = sh + Vector((sx * 0.14, -0.05, -L * 0.85))
            hd = Vector((sx * 0.05, -0.24 * s.w, s.z(0.5 if side == 'l' else 0.42)))
        ball(sh, r * 1.4, sleeve)
        tube(sh, el, r * 1.3, r * 1.0, sleeve)
        tube(el, hd, r * 1.02, r * 0.78, mat(d['forearm']) if d.get('forearm') else sleeve)
        if d.get('cuffs'):
            tube(el.lerp(hd, 0.68), el.lerp(hd, 0.9), r * 1.15, r * 1.05, mat(d['cuffs'], 0.6))
        glove = mat(d['gloves'], 0.6) if d.get('gloves') else s.skin
        ball(hd + (hd - el).normalized() * s.hand * 0.6, (s.hand, s.hand * 0.9, s.hand * 1.15), glove)
        s.hands[side] = hd + (hd - el).normalized() * s.hand * 0.6


def head(s):
    d, r, c = s.d, s.hr, s.head
    mask = d.get('mask')
    ball(c, (r * 0.92, r * 0.94, r), s.skin, 4)
    ball(c + Vector((0, -r * 0.5, -r * 0.45)), (r * 0.55, r * 0.45, r * 0.4), s.skin)
    for sx in (-1, 1):
        e = c + Vector((sx * r * 0.34, -r * 0.86, r * 0.02))
        ball(e, (r * 0.14, r * 0.07, r * 0.1), mat(d.get('eye_white', 'f4f1ea'), 0.3, grain=0))
        ball(e + Vector((0, -r * 0.055, 0)), r * 0.068, mat(d.get('eyes', '2a1c14'), 0.2, glow=d.get('eye_glow', 0.0), grain=0))
        box(e + Vector((0, -r * 0.02, r * 0.17)), (r * 0.2, r * 0.07, r * 0.04), mat(d.get('brow', d.get('hair', '4a2f1c'))), r * 0.03, (0, -sx * d.get('frown', 0.0), 0))
        ears = d.get('ears')
        if ears:
            cone(c + Vector((sx * r * 0.8, 0, r * 0.05)), c + Vector((sx * r * (1.0 + ears), r * 0.15, r * 0.3)), r * 0.22, s.skin)
        else:
            ball(c + Vector((sx * r * 0.93, 0, -r * 0.02)), (r * 0.11, r * 0.16, r * 0.24), s.skin)
    n = d.get('nose', 1.0)
    ball(c + Vector((0, -r * (0.93 + 0.08 * n), -r * 0.22)), (r * 0.14 * n, r * 0.17 * n, r * 0.17 * n), s.skin)
    if not d.get('beard'):
        box(c + Vector((0, -r * 0.88, -r * 0.55)), (r * 0.24, r * 0.05, r * 0.035), mat(d.get('lips', '8a4a40')), r * 0.02)
    if d.get('tusks'):
        for sx in (-1, 1):
            cone(c + Vector((sx * r * 0.3, -r * 0.8, -r * 0.6)), c + Vector((sx * r * 0.36, -r * 1.02, -r * 0.3)), r * 0.09, mat(BONE))
    if mask:
        ball(c + Vector((0, -r * 0.12, -r * 0.42)), (r * 0.96, r * 0.95, r * 0.55), mat(mask))
    if d.get('patch'):
        ball(c + Vector((r * 0.34, -r * 0.93, r * 0.02)), (r * 0.22, r * 0.06, r * 0.2), mat('17130f'))
        rings([(c + Vector((0, 0, r * 0.12)), r * 0.95, r * 0.97), (c + Vector((0, 0, r * 0.2)), r * 0.94, r * 0.96)], mat('17130f'), 20)


def hair(s):
    d, r, c = s.d, s.hr, s.head
    style, m = d.get('hair_style', 'short'), mat(d.get('hair', '4a2f1c'), 0.75, grain=0.3)
    if style and style != 'bald':
        cap = [((0, r * 0.14, r * 0.12), (r * 1.0, r * 0.96, r * 0.98)), ((0, r * 0.28, -r * 0.12), (r * 0.9, r * 0.82, r * 0.82))]
        for off, rad in cap:
            ball(c + Vector(off), rad, m)
    if style in ('long', 'braids'):
        rings([(c + Vector((0, r * 0.45, r * 0.1)), r * 0.95, r * 0.55), (c + Vector((0, r * 0.62, -r * 0.9)), r * 0.98, r * 0.42),
               (c + Vector((0, r * 0.7, -r * 1.75)), r * 0.7, r * 0.2)], m)
    if style == 'braids':
        for sx in (-1, 1):
            for k in range(7):
                ball(c + Vector((sx * r * 0.82, -r * 0.25 - k * r * 0.07, -r * 0.45 - k * r * 0.33)), r * (0.24 - k * 0.012), m, 2)
            ball(c + Vector((sx * r * 0.82, -r * 0.74, -r * 2.75)), r * 0.13, mat(d.get('trim', GOLD)), 2)
    if style == 'bun':
        ball(c + Vector((0, r * 0.75, r * 0.7)), r * 0.48, m)
    if style == 'mohawk':
        for k in range(9):
            a = -0.7 + k * 0.28
            p = c + Vector((0, math.sin(a) * r, math.cos(a) * r))
            cone(p, p + Vector((0, math.sin(a) * r * 0.7, math.cos(a) * r * 0.7)), r * 0.2, m, 6)
    if style == 'wild':
        rnd = random.Random(7)
        for k in range(60):
            v = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.4, 1), rnd.uniform(-0.1, 1))).normalized()
            cone(c + v * r * 0.85, c + v * r * rnd.uniform(1.35, 1.7) + Vector((0, 0.02, -0.03)), r * 0.17, m, 5)
    beard = d.get('beard')
    if beard:
        b = mat(d.get('beard_color', d.get('hair', '4a2f1c')), 0.8, grain=0.3)
        ball(c + Vector((0, -r * 0.62, -r * 0.55)), (r * 0.66, r * 0.42, r * 0.3), b)
        ball(c + Vector((0, -r * 0.92, -r * 0.42)), (r * 0.42, r * 0.14, r * 0.11), b)
        if beard in ('long', 'braided'):
            rings([(c + Vector((0, -r * 0.6, -r * 0.6)), r * 0.62, r * 0.4), (c + Vector((0, -r * 0.82, -r * 1.35)), r * 0.45, r * 0.26),
                   (c + Vector((0, -r * 0.84, -r * 2.2)), r * 0.08, r * 0.06)], b)
        if beard == 'braided':
            rings([(c + Vector((0, -r * 0.82, -r * 1.7)), r * 0.3, r * 0.2), (c + Vector((0, -r * 0.82, -r * 1.85)), r * 0.28, r * 0.19)], iron(GOLD))
        if beard == 'mustache':
            for sx in (-1, 1):
                cone(c + Vector((0, -r * 0.98, -r * 0.4)), c + Vector((sx * r * 0.85, -r * 0.75, -r * 0.8)), r * 0.14, b)


def hat(s):
    d, r, c = s.d, s.hr, s.head
    kind = d.get('hat')
    if not kind:
        return
    col = d.get('hat_color', '6a4a2c')
    m, t = mat(col), mat(d.get('hat_trim', 'c8b58a'))
    up = lambda z, y=0: c + Vector((0, y * r, z * r))
    disc = lambda z, rad, mm, th=0.08, droop=0.0: rings([(up(z - droop), rad * r, rad * r), (up(z), rad * r * 0.6, rad * r * 0.6), (up(z + th), rad * r * 0.55, rad * r * 0.55)], mm, 26)
    dome = lambda mm, g=1.0, z=0.38: rings([(up(z), r * g, r * g), (up(z + 0.45), r * 0.88 * g, r * 0.9 * g), (up(z + 0.72), r * 0.5 * g, r * 0.52 * g), (up(z + 0.82), r * 0.08, r * 0.08)], mm, 22)
    if kind == 'straw':
        disc(0.52, 1.9, m, 0.12, 0.12)
        dome(m, 0.9, 0.55)
        rings([(up(0.66), r * 0.93, r * 0.93), (up(0.84), r * 0.88, r * 0.88)], t, 22)
    elif kind == 'felt':
        disc(0.55, 1.55, m, 0.1, 0.02)
        rings([(up(0.6), r, r), (up(1.25), r * 0.8, r * 0.8), (up(1.4), r * 0.3, r * 0.3)], m, 20)
        cone(up(0.95) + Vector((r * 0.7, 0, 0)), up(1.9) + Vector((r * 1.3, r * 0.7, 0)), r * 0.16, t, 6)
    elif kind == 'cap':
        dome(m, 1.03, 0.3)
        ball(up(1.05, 0.5), (r * 0.55, r * 0.7, r * 0.3), m)
    elif kind == 'point':
        disc(0.5, 1.45, m, 0.08)
        rings([(up(0.55), r * 0.98, r * 0.98), (up(1.5), r * 0.55, r * 0.55), (up(2.2, 0.35), r * 0.24, r * 0.24), (up(2.45, 1.1), 0.004, 0.004)], m, 16)
        rings([(up(0.66), r * 0.96, r * 0.96), (up(0.85), r * 0.86, r * 0.86)], t, 22)
    elif kind in ('hood', 'cowl'):
        deep = 1.0 if kind == 'hood' else 1.12
        rings([(up(-1.25, 0.05), s.sw * 1.0, s.sw * 0.72), (up(-0.85, 0.25), r * 1.25 * deep, r * 1.05), (up(0.0, 0.42), r * 1.2 * deep, r * 0.95),
               (up(0.85, 0.3), r * 0.95 * deep, r * 0.85), (up(1.28, 0.3), r * 0.3, r * 0.3)], m, 22)
        edge = [c + Vector((math.sin(a) * r * 1.04 * deep, -r * (0.42 if kind == 'hood' else 0.62), math.cos(a) * r * 1.12 + r * 0.02)) for a in [-2.3 + k * 4.6 / 16 for k in range(17)]]
        for p0, p1 in zip(edge, edge[1:]):
            tube(p0, p1, r * 0.13, r * 0.13, m, 8)
        if kind == 'hood':
            cone(up(0.9, 0.8), up(0.2, 2.2), r * 0.5, m)
    elif kind == 'kerchief':
        dome(m, 1.04, 0.2)
        ball(up(0.0, 0.95), (r * 0.7, r * 0.45, r * 0.75), m)
        for sx in (-1, 1):
            cone(up(-0.15, 1.1), up(-1.1, 1.3) + Vector((sx * r * 0.4, 0, 0)), r * 0.2, m, 6)
    elif kind == 'beret':
        rings([(up(0.45), r * 1.02, r * 1.02), (up(0.66), r * 1.1, r * 1.1)], t, 22)
        ball(up(0.9) + Vector((r * 0.25, 0, 0)), (r * 1.45, r * 1.4, r * 0.45), m)
        for k in range(3):
            cone(up(1.0, -0.5) + Vector((r * (0.9 + k * 0.12), 0, 0)), up(2.1 - k * 0.25, 0.9 + k * 0.3) + Vector((r * 1.3, 0, 0)), r * 0.15, mat(('b8432f', 'e8efee', '4fc3b0')[k]), 6)
    elif kind in ('kettle', 'nasal', 'bascinet', 'horned', 'greathelm', 'winged'):
        metal = iron(col)
        if kind == 'greathelm':
            rings([(up(-1.05), r * 1.02, r * 1.05), (up(0.2), r * 1.14, r * 1.16), (up(0.95), r * 1.08, r * 1.1), (up(1.2), r * 0.5, r * 0.5)], metal, 18)
            box(up(0.05, -1.17), (r * 0.85, r * 0.05, r * 0.09), mat('0c0c10'), 0.002)
            box(up(-0.15, -1.18), (r * 0.09, r * 0.06, r * 0.8), iron(d.get('hat_trim', GOLD)))
        else:
            dome(metal, 1.08, 0.25)
            rings([(up(0.24), r * 1.11, r * 1.11), (up(0.42), r * 1.1, r * 1.1)], iron(d.get('hat_trim', STEEL)), 22)
        if kind == 'kettle':
            disc(0.36, 1.6, metal, 0.1, 0.14)
        if kind == 'nasal':
            box(up(0.02, -1.08), (r * 0.09, r * 0.05, r * 0.36), metal)
        if kind == 'bascinet':
            cone(up(0.9), up(1.9, 0.15), r * 0.55, metal, 16)
            for sx in (-1, 1):
                box(up(-0.35) + Vector((sx * r * 0.95, -r * 0.15, 0)), (r * 0.1, r * 0.45, r * 0.62), metal, r * 0.08)
        if kind == 'horned':
            for sx in (-1, 1):
                rings([(up(0.6) + Vector((sx * r, 0, 0)), r * 0.24, r * 0.24), (up(0.95) + Vector((sx * r * 1.6, 0, 0)), r * 0.17, r * 0.17),
                       (up(1.7, -0.2) + Vector((sx * r * 1.65, 0, 0)), 0.004, 0.004)], mat(BONE, 0.5), 10)
        if kind == 'winged':
            for sx in (-1, 1):
                for k in range(3):
                    x = sx * r * 1.05
                    slab([up(0.3 + k * 0.1) + Vector((x, 0, 0)), up(1.9 - k * 0.45, 0.5 + k * 0.35) + Vector((x * 1.5, 0, 0)), up(0.55 + k * 0.05, 0.55) + Vector((x, 0, 0))], 0.014, mat(BONE))
    elif kind == 'crown':
        rings([(up(0.55), r * 0.9, r * 0.92), (up(0.82), r * 0.95, r * 0.97)], iron(col), 24)
        for k in range(8):
            a = k * math.tau / 8
            p = up(0.8) + Vector((math.sin(a) * r * 0.9, -math.cos(a) * r * 0.92, 0))
            cone(p, p + Vector((0, 0, r * (0.75 if k % 2 == 0 else 0.45))), r * 0.14, iron(col), 6)
        ball(up(0.68, -0.97), r * 0.11, mat(d.get('gem', 'c01830'), 0.1, glow=0.6))
    elif kind == 'antlers':
        for sx in (-1, 1):
            a = up(0.7) + Vector((sx * r * 0.6, 0, 0))
            b = up(1.6, 0.2) + Vector((sx * r * 1.3, 0, 0))
            e = up(2.6, 0.0) + Vector((sx * r * 1.6, 0, 0))
            for p, q in ((a, b), (b, e), (b, b + Vector((sx * r * 0.9, -r * 0.3, r * 0.3))), (a.lerp(b, 0.6), a.lerp(b, 0.6) + Vector((0, -r * 0.5, r * 0.6)))):
                tube(p, q, r * 0.11, r * 0.05, mat(BONE), 8)


def cape(s):
    d = s.d
    if d.get('cape'):
        length = d.get('cape_len', 0.8)
        low = max(s.z(0.9) * (1 - length), 0.06)
        w = s.sw
        from forge import obj
        rows = []
        for k in range(9):
            f = k / 8
            zz = s.z(0.94) + (low - s.z(0.94)) * f
            half = w * (0.95 + f * d.get('cape_wide', 0.85))
            y = 0.135 * s.w + f * 0.2
            rows.append([(x / 4 * half, y - (abs(x) / 4) ** 2 * 0.13 * (1 - f * 0.6) + math.sin(x * 2.6) * 0.025 * f, zz + (0.04 * abs(math.sin(x * 2)) if k == 8 and d.get('tattered') else 0) * 3) for x in range(-4, 5)])
        vs = [p for r in rows for p in r]
        fs = [(r * 9 + i, r * 9 + i + 1, (r + 1) * 9 + i + 1, (r + 1) * 9 + i) for r in range(8) for i in range(8)]
        ob = obj(vs, fs, mat(d['cape']))
        md = ob.modifiers.new('s', 'SOLIDIFY')
        md.thickness, md.offset = 0.012, 0
    if d.get('fur'):
        rnd = random.Random(3)
        m = mat(d['fur'], 0.95, grain=0.35)
        for k in range(46):
            a = k * math.tau / 46
            p = Vector((math.sin(a) * s.sw * 0.98, -math.cos(a) * 0.135 * s.w, s.z(0.93) - (0.05 if math.cos(a) > 0.5 else 0)))
            ball(p, (0.055 * s.w, 0.055 * s.w, 0.05), m, 2, False)
            cone(p, p + Vector((math.sin(a) * 0.06, -math.cos(a) * 0.05, rnd.uniform(-0.09, -0.04))), 0.028, m, 5)


def scarf(s):
    c = s.d.get('scarf')
    if c:
        rings([((0, -0.01, s.neck - 0.03), 0.1 * s.w, 0.095 * s.w), ((0, -0.01, s.neck + 0.05), 0.08 * s.w, 0.08 * s.w)], mat(c), 18)
        panel(s, c, 0.45, 0.95, 0.045, 0.055, 0.03)


def build(d):
    """Construit le modèle à l'origine, face à -y."""
    from props import PROPS
    s = Body(d)
    legs(s)
    torso(s)
    armor(s)
    for p in d.get('panels', []):
        panel(s, *p)
    arms(s)
    head(s)
    hair(s)
    hat(s)
    cape(s)
    scarf(s)
    for item in d.get('props', []):
        name, *args = item if isinstance(item, (tuple, list)) else (item,)
        PROPS[name](s, *args)
    return s
