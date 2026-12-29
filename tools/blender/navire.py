"""Le grand navire de la salle d'attente (view/voyage/ship_view.gd) : coque à clins, pont dégagé, gaillards,
mât, voile, écus et fanaux. python navire.py <dossier> [brouillon]
Repère : la proue vers -z, la ligne de flottaison à y = 0. Matières « tunique » et « galon » : la toile,
ses bandes et les écus, teintés par le jeu ; « lueur » : le verre des fanaux.
Les cotes du pont, des sièges et des fanaux sont reprises dans src/view/voyage/voyage_settings.gd."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *

OUT = os.path.abspath(sys.argv[1])
DRAFT = 'brouillon' in sys.argv
SIDE = 512 if DRAFT else 2048
clear()
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
plank = matter('bordage', C(84, 54, 34), C(150, 102, 64), 5, stretch=(1, 0.15, 1), grain=0.5, ao=1.5)
dark = matter('membrure', C(58, 37, 25), C(104, 68, 42), 8, grain=0.5, ao=1.4)
deck = matter('plancher', C(126, 94, 62), C(186, 148, 102), 5, stretch=(1, 0.15, 1), grain=0.5, ao=1.6)
rope = matter('corde', C(150, 124, 84), C(196, 170, 122), 40, ao=0.4)
iron = matter('metal', C(70, 72, 78), C(120, 122, 128), 20, ao=0.8)
cloth = matter('tunique', (0.62, 0.62, 0.62), (0.98, 0.98, 0.98), 2, weave=0.03, ao=0.3)
band = matter('galon', (0.62, 0.62, 0.62), (0.98, 0.98, 0.98), 2, weave=0.03, ao=0.3)
glow = matter('lueur', C(255, 196, 96), C(255, 226, 150), 6, ao=0.0)

BOW, STERN = -13.0, 11.0
STATIONS, STRAKES = 30, 11
LAP = 0.045
BEAM = 3.9          # demi-largeur au milieu
DECK = 1.70         # le pont
RAIL = 2.62         # le bord, au milieu
AFT = [6.4, 3.45]   # gaillard d'arrière : où il commence, sa hauteur
FORE = [-8.6, 2.55] # gaillard d'avant
MAST = -4.4
near, far = [], []  # vus de près (le pont) ou de loin : la place de chacun dans l'image


def section(z):
    """Demi-largeur, hauteur du bord et de la quille à cette longueur."""
    u = min(max((z - BOW) / (STERN - BOW), 0.0), 1.0)
    full = math.sin(math.pi * u ** 0.86) ** 0.55
    if u > 0.55: # l'arrière reste large sous le gaillard
        full = max(full, 0.62 * (1.0 - ((u - 0.55) / 0.45) ** 6) + 0.10)
    rise = abs(u - 0.52) * 2.0
    return BEAM * full + 0.07, RAIL + 2.5 * rise ** 2.5, -1.35 + 1.5 * rise ** 4


def skin(z, v, off=0.0):
    half, top, keel = section(z)
    a = v * math.pi * 0.5
    x = half * math.sin(a) ** 0.72 if v > 0 else 0.0
    return x + off, keel + (top - keel) * (1.0 - math.cos(a)) ** 0.86


def inner(z, y):
    """Demi-largeur intérieure à cette hauteur."""
    best, below = skin(z, 0.0)
    for k in range(1, 101):
        x, h = skin(z, k / 100)
        if h > y:
            best += (x - best) * max(y - below, 0.0) / (h - below)
            break
        best, below = x, h
    return max(best - 0.07, 0.0)


def put(ob, material, close=True):
    paint(ob, material)
    (near if close else far).append(ob)
    return ob


def beam(points, r, material, seg=6, close=True):
    """Une pièce longue le long d'une suite de points (repère du jeu)."""
    verts, faces = [], []
    for k, p in enumerate(points):
        a, b = Vector(points[max(k - 1, 0)]), Vector(points[min(k + 1, len(points) - 1)])
        d = (b - a).normalized()
        side = d.cross(Vector((0, 1, 0.01))).normalized()
        up = side.cross(d)
        rr = r[k] if isinstance(r, (list, tuple)) else r
        verts += [tuple(Vector(p) + (side * math.cos(math.tau * j / seg) + up * math.sin(math.tau * j / seg)) * rr) for j in range(seg)]
    for k in range(len(points) - 1):
        faces += [(k * seg + j, k * seg + (j + 1) % seg, (k + 1) * seg + (j + 1) % seg, (k + 1) * seg + j) for j in range(seg)]
    n = len(points) - 1
    faces += [tuple(range(seg)), tuple(n * seg + j for j in range(seg))]
    return put(mesh('piece', verts, faces), material, close)


def strake(side, i):
    verts, faces = [], []
    lo, hi = i / STRAKES, (i + 1) / STRAKES
    for k in range(STATIONS + 1):
        z = BOW + (STERN - BOW) * k / STATIONS
        for v, off in ((max(lo - 0.012, 0.0), LAP if i else 0.0), ((lo + hi) / 2, LAP * 0.5), (hi, 0.0)):
            x, y = skin(z, v, off)
            verts.append((side * x, y, z))
    for k in range(STATIONS):
        for j in range(2):
            a = k * 3 + j
            faces.append((a, a + 1, a + 4, a + 3))
    ob = mesh('clin', verts, faces)
    apply(ob, 'SOLIDIFY', thickness=0.08, offset=0.0)
    put(ob, plank, i >= STRAKES - 4)


def floor(z0, z1, y, wide=0.30):
    """Un pont : des planches d'un seul tenant, taillées selon la courbe du bordé, sur un fond sombre.
    Une fourrure le long du bord couvre leurs bouts."""
    line = [z0 + (z1 - z0) * k / 40 for k in range(41)]
    reach = [inner(z, y) + 0.04 for z in line] # un peu dans le bordé : aucun jour
    verts = [(s * r, y - 0.06, z) for z, r in zip(line, reach) for s in (-1, 1)]
    put(mesh('fond', verts, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(40)]), dark)
    count = int(BEAM / wide) + 1
    for n in range(-count, count + 1):
        lo, hi = n * wide - wide / 2 + 0.012, n * wide + wide / 2 - 0.012
        rows = [(z, max(lo, -r), min(hi, r)) for z, r in zip(line, reach)]
        rows = [row for row in rows if row[2] - row[1] > 0.004]
        if len(rows) < 2:
            continue
        verts, faces = [], []
        for z, left, right in rows:
            verts += [(left, y - 0.05, z), (left, y, z), (right, y, z), (right, y - 0.05, z)]
        for k in range(len(rows) - 1):
            faces += [(4 * k + j, 4 * k + (j + 1) % 4, 4 * k + 4 + (j + 1) % 4, 4 * k + 4 + j) for j in range(4)]
        last = 4 * (len(rows) - 1)
        faces += [(0, 1, 2, 3), (last, last + 1, last + 2, last + 3)]
        put(mesh('planche', verts, faces), deck)
    for s in (-1, 1):
        beam([(s * max(r - 0.05, 0.0), y + 0.02, z) for z, r in zip(line, reach)][::2], 0.07, dark, 6)


def transom():
    """Le tableau : il ferme la poupe entre les deux flancs, de la quille à la lisse."""
    for i in range(STRAKES):
        rows = [skin(STERN, i / STRAKES), skin(STERN, (i + 0.5) / STRAKES), skin(STERN, (i + 1) / STRAKES)]
        verts = [(s * (x + 0.03), y, STERN + back) for back in (-0.07, 0.05) for x, y in rows for s in (-1, 1)]
        n = len(rows) * 2
        ring = [0, 2, 4, 5, 3, 1]
        faces = [tuple(ring), tuple(n + j for j in ring)]
        faces += [(a, b, n + b, n + a) for a, b in zip(ring, ring[1:] + ring[:1])]
        put(mesh('tableau', verts, faces), plank)
    half, top, _ = section(STERN)
    beam([(-half, top + 0.04, STERN), (half, top + 0.04, STERN)], 0.115, dark, 7)


def railing(points, height=0.86):
    """Une rambarde à balustres le long de ces points."""
    for a, b in zip(points, points[1:]):
        va, vb = Vector(a), Vector(b)
        n = max(int((vb - va).length / 0.42), 1)
        for k in range(n + 1):
            p = va.lerp(vb, k / n)
            thick = 0.075 if k in (0, n) else 0.038
            beam([tuple(p), (p.x, p.y + height * 0.5, p.z), (p.x, p.y + height, p.z)], [thick, thick * 1.35, thick], dark, 6)
        beam([(a[0], a[1] + height, a[2]), (b[0], b[1] + height, b[2])], 0.062, dark, 6)


def lantern(x, y, z, size=1.0):
    """Un fanal : verre qui luit, montants et chapeau de fer."""
    put(loft([[y - 0.17 * size, 0.09 * size, 0.09 * size, x, z], [y, 0.13 * size, 0.13 * size, x, z], [y + 0.17 * size, 0.09 * size, 0.09 * size, x, z]], 8), glow)
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        beam([(x + math.cos(a) * 0.10 * size, y - 0.19 * size, z + math.sin(a) * 0.10 * size), (x + math.cos(a) * 0.145 * size, y, z + math.sin(a) * 0.145 * size), (x + math.cos(a) * 0.10 * size, y + 0.19 * size, z + math.sin(a) * 0.10 * size)], 0.014 * size, iron, 4)
    put(loft([[y + 0.18 * size, 0.17 * size, 0.17 * size, x, z], [y + 0.26 * size, 0.08 * size, 0.08 * size, x, z], [y + 0.33 * size, 0.02 * size, 0.02 * size, x, z]], 8), iron)
    put(loft([[y - 0.24 * size, 0.08 * size, 0.08 * size, x, z], [y - 0.18 * size, 0.13 * size, 0.13 * size, x, z]], 8), iron)


def barrel(x, y, z, r=0.33, h=0.86):
    put(loft([[y, r * 0.82, r * 0.82, x, z], [y + h * 0.25, r * 0.97, r * 0.97, x, z], [y + h * 0.5, r, r, x, z], [y + h * 0.75, r * 0.97, r * 0.97, x, z], [y + h, r * 0.82, r * 0.82, x, z]], 14), plank)
    for v, wide in ((0.14, 0.93), (0.36, 1.01), (0.64, 1.01), (0.86, 0.93)):
        put(loft([[y + h * v - 0.025, r * wide, r * wide, x, z], [y + h * v + 0.025, r * wide, r * wide, x, z]], 14), iron)


def crate(x, y, z, half, turn=0.0):
    put(box((x, y + half, z), (half, half, half), 0.02, (0, turn, 0)), deck)
    c, s = math.cos(turn), math.sin(turn)
    for a in (-1, 1): # montants d'angle
        for b in (-1, 1):
            dx, dz = a * half * 0.94, b * half * 0.94
            put(box((x + dx * c + dz * s, y + half, z - dx * s + dz * c), (0.055, half + 0.012, 0.055), 0.01, (0, turn, 0)), dark)


def coil(x, y, z, r=0.34):
    put(loft([[y, r * 0.9, r * 0.9, x, z], [y + 0.06, r, r, x, z], [y + 0.12, r * 0.88, r * 0.88, x, z], [y + 0.18, r * 0.94, r * 0.94, x, z], [y + 0.24, r * 0.74, r * 0.74, x, z]], 14), rope)


# --- La coque ---
for s in (-1, 1):
    for i in range(STRAKES):
        strake(s, i)
transom()
line = [BOW + (STERN - BOW) * k / 26 for k in range(27)]
for s in (-1, 1):
    beam([(s * section(z)[0], section(z)[1] + 0.04, z) for z in line], 0.115, dark, 7)        # lisse
    beam([(s * (skin(z, 0.80)[0] + 0.05), skin(z, 0.80)[1], z) for z in line], 0.085, dark, 6, False) # préceinte
beam([(0, section(z)[2] - 0.05, z) for z in line], 0.13, dark, 6, False)                       # quille
for k in range(-8, 8): # membrures, à l'intérieur du bord
    z = -0.8 + k * 1.15
    if not BOW + 1.5 < z < STERN - 0.8:
        continue
    y = AFT[1] if z > AFT[0] else FORE[1] if z < FORE[0] else DECK
    top = section(z)[1]
    if top - y < 0.3:
        continue
    for s in (-1, 1):
        beam([(s * inner(z, y + (top - y) * f), y + (top - y) * f, z) for f in (0.0, 0.33, 0.66, 0.97)], 0.075, dark, 5)

# L'étrave monte et s'enroule autour du fanal ; l'étambot, plus court, se recourbe.
curl = [(0, -0.6, BOW + 0.75), (0, 1.0, BOW + 0.12), (0, 3.0, BOW - 0.15), (0, 5.0, BOW - 0.45), (0, 6.5, BOW - 1.05)]
size = [0.24, 0.24, 0.23, 0.21, 0.19]
for k in range(15): # la crosse, en spirale
    a = math.radians(200 - k * 27)
    r = 0.95 - k * 0.043
    curl.append((0, 7.05 + math.sin(a) * r, BOW - 0.15 + math.cos(a) * r))
    size.append(0.18 - k * 0.008)
beam(curl, size, dark, 8, False)
beam([(0, 5.55, BOW - 0.6), (0, 5.2, BOW + 0.25), (0, 5.35, BOW + 0.95)], [0.07, 0.055, 0.04], iron, 6, False)
beam([(0, section(BOW)[2], BOW + 0.06), (0, 2.5, BOW + 0.05), (0, section(BOW)[1] + 0.04, BOW + 0.02)], 0.17, dark, 8) # ferme la proue
lantern(0, 4.95, BOW + 0.95, 1.5)
beam([(0, -0.7, STERN - 0.35), (0, 1.5, STERN + 0.05), (0, 4.0, STERN + 0.25), (0, 5.8, STERN + 0.55), (0, 6.6, STERN + 1.1), (0, 6.75, STERN + 1.6)], [0.22, 0.22, 0.20, 0.17, 0.13, 0.08], dark, 8, False)
lantern(0, 6.15, STERN + 1.55, 1.5)
# Le gouvernail et sa barre
put(box((0, 0.6, STERN + 0.62), (0.09, 1.9, 0.42), 0.04, (-0.10, 0, 0)), dark, False)
beam([(0, 4.28, STERN + 0.2), (0, 4.38, STERN - 0.7), (0, 4.42, STERN - 1.75)], [0.07, 0.055, 0.04], deck, 6)

# --- Les ponts ---
floor(FORE[0] - 0.05, AFT[0] + 0.05, DECK)
floor(AFT[0], STERN - 0.03, AFT[1])
floor(BOW + 0.2, FORE[0], FORE[1])
for z, y, s in ((AFT[0], AFT[1], 1), (FORE[0], FORE[1], -1)): # cloisons des gaillards
    half = inner(z, y)
    count = int(half * 2 / 0.34)
    for k in range(count):
        x = -half + (k + 0.5) * half * 2 / count
        put(box((x, (DECK + y) / 2, z + s * 0.04), (half / count - 0.01, (y - DECK) / 2, 0.035), 0.008), plank)
    beam([(-half, y - 0.02, z), (half, y - 0.02, z)], 0.085, dark, 6)
# La porte de la cabine
put(box((1.45, DECK + 0.72, AFT[0] - 0.03), (0.44, 0.72, 0.05), 0.02), deck)
for x in (0.97, 1.93):
    beam([(x, DECK, AFT[0] - 0.04), (x, DECK + 1.52, AFT[0] - 0.04)], 0.06, dark, 6)
beam([(0.93, DECK + 1.52, AFT[0] - 0.04), (1.97, DECK + 1.52, AFT[0] - 0.04)], 0.07, dark, 6)
for y in (0.35, 1.1):
    put(box((1.45, DECK + y, AFT[0] - 0.09), (0.42, 0.035, 0.012), 0.005), iron)
# L'escalier du gaillard d'arrière, à bâbord ; deux marches à l'avant
STEPS = 7
for k in range(STEPS):
    y = DECK + (AFT[1] - DECK) * (k + 1) / STEPS
    put(box((-1.75, y - 0.04, AFT[0] - 0.12 - (STEPS - 1 - k) * 0.27), (0.62, 0.04, 0.16), 0.012), deck)
for x in (-2.40, -1.10):
    beam([(x, DECK, AFT[0] - 0.12 - STEPS * 0.27), (x, AFT[1] - 0.05, AFT[0] - 0.05)], 0.085, dark, 5)
    beam([(x, DECK + 0.9, AFT[0] - 0.12 - STEPS * 0.27), (x, AFT[1] + 0.86, AFT[0] - 0.05)], 0.05, dark, 6)
    beam([(x, DECK, AFT[0] - 0.12 - STEPS * 0.27), (x, DECK + 0.95, AFT[0] - 0.12 - STEPS * 0.27)], 0.065, dark, 6)
put(box((0, DECK + 0.21, FORE[0] + 0.45), (0.7, 0.21, 0.2), 0.02), deck)
put(box((0, DECK + 0.42, FORE[0] + 0.2), (0.7, 0.42, 0.14), 0.02), deck)
half = inner(AFT[0], AFT[1])
railing([(-1.05, AFT[1], AFT[0] + 0.08), (half - 0.08, AFT[1], AFT[0] + 0.08)])
railing([(-half + 0.08, AFT[1], AFT[0] + 0.08), (-2.45, AFT[1], AFT[0] + 0.08)])
# Deux fanaux au bord du gaillard
for x in (-1.05, half - 0.10):
    beam([(x, AFT[1] + 0.86, AFT[0] + 0.08), (x, AFT[1] + 1.50, AFT[0] + 0.08)], 0.045, iron, 6)
    lantern(x, AFT[1] + 1.76, AFT[0] + 0.08, 1.15)

# --- Le mât, la vergue et les cordages ---
beam([(0, DECK - 0.4, MAST), (0, 6.0, MAST), (0, 11.0, MAST), (0, 15.6, MAST)], [0.33, 0.30, 0.23, 0.12], dark, 12)
put(loft([[DECK, 0.62, 0.62, 0, MAST], [DECK + 0.14, 0.62, 0.62, 0, MAST], [DECK + 0.32, 0.42, 0.42, 0, MAST]], 12), dark)
for y in (3.2, 5.0, 7.0):
    put(loft([[y - 0.07, 0.36, 0.36, 0, MAST], [y + 0.07, 0.36, 0.36, 0, MAST]], 12), rope)
YARD, FOOT = 13.4, 6.7
beam([(-6.0, YARD - 0.15, MAST - 0.35), (0, YARD + 0.1, MAST - 0.35), (6.0, YARD - 0.15, MAST - 0.35)], [0.08, 0.17, 0.08], dark, 8, False)
put(loft([[14.55, 0.50, 0.50, 0, MAST], [14.65, 0.62, 0.62, 0, MAST], [15.15, 0.66, 0.66, 0, MAST], [15.25, 0.62, 0.62, 0, MAST]], 12), plank, False) # nid-de-pie
for s in (-1, 1): # haubans et leurs échelons
    feet = [(s * (section(z)[0] - 0.02), section(z)[1] + 0.06, z) for z in (MAST - 0.3, MAST + 0.7, MAST + 1.7)]
    head = Vector((s * 0.12, 13.9, MAST))
    for f in feet:
        beam([f, tuple(head)], 0.032, rope, 5)
    for k in range(1, 20):
        a, b, c = (Vector(f).lerp(head, k / 24) for f in feet)
        beam([tuple(a), tuple(b), tuple(c)], 0.018, rope, 4)
    beam([(s * 5.6, FOOT + 0.05, MAST - 0.6), (s * section(-3.3)[0], section(-3.3)[1] + 0.08, -3.3)], 0.028, rope, 5) # écoutes
    beam([(s * 5.9, YARD - 0.15, MAST - 0.35), (0, 15.0, MAST)], 0.022, rope, 4, False)
beam([(0, 15.0, MAST), (0, 6.6, BOW - 0.9)], 0.035, rope, 5, False)
beam([(0, 15.0, MAST), (0, 6.4, STERN + 0.7)], 0.035, rope, 5, False)

# --- Ce qui traîne sur le pont, hors de la place des joueurs ---
barrel(2.55, DECK, -3.3)
barrel(2.75, DECK, -2.55, 0.30, 0.78)
barrel(2.05, DECK, -2.75, 0.29, 0.76)
crate(1.5, DECK, -5.9, 0.42, 0.2)
crate(1.6, DECK + 0.84, -5.85, 0.29, 0.55)
crate(-1.9, DECK, -6.2, 0.38, -0.25)
coil(-1.35, DECK, -4.9)
coil(inner(5.91, DECK) - 0.42, DECK, 5.2, 0.34)
barrel(2.35, DECK, 5.95, 0.29, 0.76)
crate(-1.2, FORE[1], -9.6, 0.32, 0.4)
coil(0.9, FORE[1], -9.7)

# --- Les écus au bord, teintés une fois sur deux ---
for s in (-1, 1):
    for k in range(9):
        z = -6.6 + k * 1.45
        y = section(z)[1] - 0.40
        ahead, behind = section(z - 0.5)[0], section(z + 0.5)[0]
        # À plat contre le bord, dont il suit la courbe ; l'écart couvre la lisse.
        lie = Vector((s * (behind - ahead), 0, 1)).normalized()
        out = Vector((lie.z, 0, -lie.x)) * s
        heart = Vector((s * section(z)[0], y, z)) + out * 0.17
        ring = lambda r, t: [tuple(heart + out * t + lie * math.sin(math.tau * j / 24) * r + Vector((0, math.cos(math.tau * j / 24) * r, 0))) for j in range(24)]
        for r, thick, material in ((0.48, 0.035, band if k % 2 else cloth), (0.13, 0.095, iron)):
            faces = [(j, (j + 1) % 24, 24 + (j + 1) % 24, 24 + j) for j in range(24)] + [tuple(range(24)), tuple(range(24, 48))]
            put(mesh('ecu', ring(r, 0.0) + ring(r, thick), faces), material, False)
        edge = ring(0.48, 0.03)
        beam(edge + edge[:1], 0.03, iron, 5, False)

# --- La voile : gonflée vers la proue, à bandes ---
COLS, ROWS = 20, 12


def sail_at(u, v):
    x = (u - 0.5) * 2.0 * (5.75 - 0.10 * v)
    belly = math.sin(math.pi * u) ** 0.8 * math.sin(math.pi * (0.08 + 0.86 * v)) * 1.9
    return x, YARD - 0.25 - (YARD - 0.25 - FOOT) * v + 0.45 * math.sin(math.pi * u) * v, MAST - 0.52 - belly


sail = []
for c in range(0, COLS, 2):
    verts, faces = [], []
    for k in range(3):
        verts += [sail_at((c + k) / COLS, r / ROWS) for r in range(ROWS + 1)]
    n = ROWS + 1
    for k in range(2):
        faces += [(k * n + r, k * n + r + 1, (k + 1) * n + r + 1, (k + 1) * n + r) for r in range(ROWS)]
    ob = mesh('toile', verts, faces)
    apply(ob, 'SOLIDIFY', thickness=0.03, offset=0.0)
    sail.append(paint(ob, band if c % 4 == 2 else cloth))
# La flamme en tête de mât : elle bat dans le jeu, le mât à x = 0
verts, faces = [], []
for k in range(13):
    f = k / 12
    verts += [(0, 0.32 * (1 - f * 0.9), f * 3.4), (0, -0.32 * (1 - f * 0.9), f * 3.4)]
faces = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(12)]
flag = mesh('flamme', verts, faces)
apply(flag, 'SOLIDIFY', thickness=0.02, offset=0.0)
paint(flag, band)

close_up = soft(join(near, 'navire_pont'), 40)
away = soft(join(far, 'navire_coque'), 40)
sails = soft(join(sail, 'navire_voile'), 60)
flag = soft(join([flag], 'navire_flamme'), 60)
parts = [close_up, away, sails, flag]
for ob in parts:
    ob.data.calc_loop_triangles()
    print(ob.name, len(ob.data.loop_triangles))
unwrap(parts)
for ob, scale in ((close_up, 1.7), (sails, 0.45), (flag, 0.5)): # la vue de près prend plus de place
    layer = ob.data.uv_layers.active.data
    for loop in layer:
        loop.uv *= scale
only(*parts)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(margin=0.002, shape_method='AABB')
bpy.ops.object.mode_set(mode='OBJECT')
bake(parts, SIDE, OUT + '/navire.png', 4 if DRAFT else 12)
export(parts, OUT + '/navire.glb')
