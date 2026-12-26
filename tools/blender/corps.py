"""Le corps des humains, une pièce par os ou par vêtement (src/view/body_parts.gd).
python corps.py <dossier>
Les matières de ZONES sont peintes en gris : le jeu leur donne la couleur de la tenue.
Notre silhouette à nous : le chaperon de voyage à longue pointe et sa pèlerine crantée, bordés
d'or, la tunique de couleur et le bagage du naufragé. Ni fourrure ni casque à la viking."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *
import forme

forme.ALONE = False # un seul corps assemblé : la pèlerine ombre le buste

OUT = os.path.abspath(sys.argv[1])
clear()
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
GREY = (C(104, 104, 104), C(152, 152, 152))
skin = matter('peau', C(108, 104, 100), C(142, 140, 138), 14, grain=0.3, ao=0.9)
cloth = matter('chaperon', *GREY, 9, weave=0.13, grain=0.35)
hair = matter('cheveux', C(88, 88, 88), C(168, 168, 168), 40, (3, 3, 0.4), grain=0.4)
tunic = matter('tunique', *GREY, 9, weave=0.13, grain=0.35)
trim = matter('galon', *GREY, 20, weave=0.2, grain=0.4)
leather = matter('cuir', C(66, 42, 26), C(116, 78, 48), 13, grain=0.35, ao=1.4)
pale = matter('cuir_clair', C(116, 82, 50), C(168, 126, 80), 11, grain=0.35, ao=1.4)
pants = matter('braies', *GREY, 10, weave=0.16, grain=0.35)
wool = matter('laine', C(128, 118, 92), C(180, 168, 134), 12, weave=0.2, grain=0.4)
metal = matter('metal', C(112, 104, 88), C(196, 180, 140), 24, grain=0.3)
dark = matter('noir', C(24, 18, 16), C(38, 28, 24), 20)
white = matter('blanc', C(200, 192, 180), C(222, 214, 200), 20)

parts = []


def part(name, joint, pieces):
    ob = join(pieces, name)
    soft(ob)
    ob.location = vec(joint)
    parts.append(ob)


# --- Tête ---
face = fuse([ball((0, 1.635, 0.0), (0.108, 0.128, 0.118)), ball((0, 1.565, -0.035), (0.078, 0.070, 0.082)),
             ball((0, 1.668, -0.088), (0.085, 0.022, 0.034)),
             ball((0, 1.615, -0.122), (0.015, 0.040, 0.020), (0.35, 0, 0)), ball((0, 1.594, -0.130), (0.019, 0.014, 0.016)),
             ball((0.052, 1.602, -0.082), (0.032, 0.026, 0.028)), ball((-0.052, 1.602, -0.082), (0.032, 0.026, 0.028)),
             ball((0, 1.522, -0.083), (0.034, 0.024, 0.026)),
             loft([[1.44, 0.062, 0.062, 0, 0.012], [1.56, 0.058, 0.060, 0, 0.012]])], 520, 0.007, 2)
head = [paint(face, skin)]
for s in (-1, 1):
    head.append(paint(ball((s * 0.041, 1.640, -0.101), (0.019, 0.0125, 0.012), detail=2), white))
    head.append(paint(ball((s * 0.039, 1.640, -0.109), (0.0088, 0.0105, 0.008), detail=2), dark))
    head.append(paint(box((s * 0.043, 1.666, -0.116), (0.026, 0.0065, 0.008), 0.003, (0, s * 0.25, -s * 0.12)), hair))
head.append(paint(box((0, 1.560, -0.1135), (0.023, 0.0032, 0.006), 0.002), matter('bouche', C(120, 66, 54), C(140, 80, 66))))
part('tete', (0, 0, 0), head)

# --- Chaperon ---
head = []
# Mèches qui sortent du capuchon.
locks = [spike((x, 1.735, -0.075), (x * 1.35 + 0.022, 1.676 - abs(x) * 0.45 + 0.012 * math.sin(x * 90), -0.130), 0.030, 7) for x in (-0.085, -0.06, -0.035, -0.01, 0.015, 0.04, 0.065, 0.088)]
locks += [spike((s * 0.098, 1.66, -0.055), (s * 0.112, 1.50 - d, -0.085), 0.022) for s in (-1, 1) for d in (0.0, 0.03)]
head.append(paint(join(locks, 'meches'), hair))
hood = fuse([ball((0, 1.655, 0.025), (0.152, 0.168, 0.158)), ball((0, 1.70, 0.105), (0.095, 0.10, 0.115), (0.5, 0, 0)),
             ball((0, 1.56, 0.03), (0.135, 0.10, 0.125))], 620, 0.010, 3,
            cut=ball((0, 1.615, -0.115), (0.112, 0.150, 0.155)))
head.append(paint(hood, cloth))
rim = []
for k in range(28): # galon d'or autour du visage
    a, b = math.tau * k / 28, math.tau * (k + 1) / 28
    p = lambda t, g: (math.cos(t) * 0.112 * g, 1.622 + math.sin(t) * 0.146 * g, -0.076 + 0.036 * math.sin(t))
    q = lambda t, g: (p(t, g)[0], p(t, g)[1], p(t, g)[2] - 0.022)
    v = [p(a, 0.98), p(b, 0.98), p(b, 1.16), p(a, 1.16), q(a, 1.0), q(b, 1.0), q(b, 1.12), q(a, 1.12)]
    rim.append(mesh('galon', v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6)]))
head.append(paint(join(rim, 'galon'), trim))
# La longue pointe du chaperon, qui retombe sur l'épaule.
tail = [(0, 1.76, 0.11, 0.070), (0.03, 1.77, 0.20, 0.052), (0.07, 1.70, 0.275, 0.042), (0.11, 1.58, 0.300, 0.036), (0.14, 1.45, 0.300, 0.031), (0.155, 1.33, 0.290, 0.028)]
tail = fuse([ball(p[:3], (p[3],) * 3, detail=2) for a, b in zip(tail, tail[1:]) for p in [tuple(a[i] + (b[i] - a[i]) * f / 5 for i in range(4)) for f in range(5)]], 220, 0.010, 3)
head.append(paint(tail, cloth))
head.append(paint(ball((0.157, 1.30, 0.288), (0.030, 0.036, 0.030), detail=2), trim))
part('chaperon', (0, 0, 0), head)

# --- Tête nue : cheveux en mèches, barbe ---
mop = fuse([ball((0, 1.70, 0.020), (0.128, 0.085, 0.138)), ball((0, 1.62, 0.075), (0.118, 0.115, 0.080)),
            ball((0.05, 1.735, -0.055), (0.070, 0.040, 0.075)), ball((-0.05, 1.725, -0.045), (0.065, 0.040, 0.075))], 420, 0.010, 2,
           cut=ball((0, 1.60, -0.105), (0.098, 0.105, 0.110)))
strands = [spike((x, 1.755, -0.08), (x * 1.4 + 0.02, 1.692 - abs(x) * 0.3, -0.142), 0.026, 6) for x in (-0.07, -0.04, -0.01, 0.02, 0.05, 0.075)]
strands += [spike((x, 1.58, 0.13), (x * 1.15, 1.465 - 0.02 * math.cos(x * 60), 0.125), 0.030, 6) for x in (-0.09, -0.055, -0.02, 0.02, 0.055, 0.09)]
strands += [spike((s * 0.112, 1.66, -0.03), (s * 0.116, 1.545, -0.05), 0.022, 6) for s in (-1, 1)]
part('cheveux', (0, 0, 0), [paint(mop, hair), paint(join(strands, 'meches'), hair)])
chin = fuse([ball((0, 1.535, -0.075), (0.078, 0.050, 0.052)), ball((0, 1.500, -0.085), (0.050, 0.055, 0.038)),
             ball((0.066, 1.565, -0.045), (0.026, 0.055, 0.045)), ball((-0.066, 1.565, -0.045), (0.026, 0.055, 0.045)),
             ball((0, 1.577, -0.118), (0.036, 0.009, 0.012))], 240, 0.007, 1)
part('barbe', (0, 0, 0), [paint(chin, hair)])

# --- Buste ---
BAG_RISE = 0.13 # le sac monté entre les omoplates (m)
ELBOW = 0.265 # de l'épaule au coude ; ANKLE : la cheville sous le genou (src/view/body_parts.gd)
ANKLE = -0.335
body = [paint(fuse([loft([[0.84, 0.170, 0.118, 0, 0], [0.95, 0.192, 0.138, 0, 0], [1.12, 0.228, 0.152, 0, 0],
                         [1.28, 0.268, 0.164, 0, 0.004], [1.39, 0.272, 0.150, 0, 0.008], [1.45, 0.185, 0.115, 0, 0.01], [1.50, 0.09, 0.08, 0, 0.012]]),
                   ball((0.10, 1.27, -0.075), (0.115, 0.10, 0.085)), ball((-0.10, 1.27, -0.075), (0.115, 0.10, 0.085))], 520, 0.014, 4), tunic)]
part('buste', (0, 0, 0), body)
# Le bassin reste au-dessus des jambes quand le buste se penche ou se tourne.
body = []
skirt = loft([[0.565, 0.262, 0.205, 0, 0.005], [0.70, 0.250, 0.196, 0, 0.004], [0.86, 0.216, 0.160, 0, 0], [0.90, 0.20, 0.146, 0, 0]], 36, 0.055, 9)
body.append(paint(skirt, tunic))
body.append(paint(loft([[0.552, 0.268, 0.211, 0, 0.005], [0.592, 0.264, 0.207, 0, 0.005]], 36, 0.055, 9), trim))
body.append(paint(loft([[0.865, 0.217, 0.162, 0, 0], [0.880, 0.224, 0.169, 0, 0], [0.925, 0.222, 0.167, 0, 0], [0.940, 0.213, 0.158, 0, 0]], 20), leather))
body.append(paint(box((0, 0.902, -0.171), (0.036, 0.032, 0.010), 0.006), metal))
body.append(paint(box((0, 0.902, -0.180), (0.020, 0.017, 0.006), 0.003), dark))
body.append(paint(box((0.052, 0.80, -0.182), (0.017, 0.085, 0.008), 0.004, (0.12, 0, 0.1)), leather)) # bout de ceinture
pouch = fuse([box((-0.165, 0.835, -0.125), (0.052, 0.058, 0.036), 0.02), ], 120, 0.010, 2)
body.append(paint(pouch, pale))
body.append(paint(box((-0.165, 0.868, -0.130), (0.056, 0.028, 0.040), 0.012), leather))
part('bassin', (0, 0, 0), body)
body = []
# Pèlerine crantée : des languettes en écusson, bordées d'or.
body.append(paint(loft([[1.315, 0.425, 0.232, 0, 0.008], [1.40, 0.418, 0.215, 0, 0.008], [1.475, 0.345, 0.180, 0, 0.010], [1.505, 0.200, 0.150, 0, 0.016], [1.528, 0.125, 0.105, 0, 0.030]], 32), cloth))
TABS = 16
flaps, hems = [], []
for k in range(TABS):
    for grow, drop, store in ((1.0, 0.0, flaps), (0.985, 0.020, hems)):
        a, b = math.tau * k / TABS, math.tau * (k + 1) / TABS
        at = lambda t, y, g: (math.cos(t) * 0.425 * g * grow, y, 0.008 + math.sin(t) * 0.232 * g * grow)
        m = (a + b) / 2
        outer = [at(a, 1.33, 1), at(b, 1.33, 1), at(b - 0.02, 1.255 - drop, 1.02), at(m, 1.205 - drop * 1.6, 1.035), at(a + 0.02, 1.255 - drop, 1.02)]
        inner = [(x * 0.965, y, z * 0.955) for x, y, z in outer]
        store.append(mesh('languette', outer + inner, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 8, 7), (3, 4, 9, 8), (4, 0, 5, 9)]))
body.append(paint(join(flaps, 'languettes'), cloth))
body.append(paint(join(hems, 'ourlets'), trim))
body.append(paint(ball((0, 1.465, -0.180), (0.030, 0.030, 0.014), detail=2), metal)) # fibule
part('pelerine', (0, 0, 0), body)
body = []
for s in (-1, 1): # bretelles
    body.append(paint(box((s * 0.150, 1.10, -0.158), (0.023, 0.185, 0.009), 0.005, (-0.06, 0, s * 0.10)), pale))
# Sac : corps, rabat, poche, courroies, couverture roulée. Dessiné bas, puis monté de BAG_RISE
# (même valeur que CosmeticMesh.BAG_RISE, pour le blason cousu dessus).
bag_from = len(body)
bag = fuse([box((0, 1.06, 0.245), (0.178, 0.185, 0.082), 0.05), ball((0, 0.99, 0.275), (0.165, 0.125, 0.085))], 260, 0.016, 5)
body.append(paint(bag, pale))
body.append(paint(fuse([box((0, 1.185, 0.250), (0.186, 0.075, 0.094), 0.035), box((0, 1.10, 0.335), (0.120, 0.060, 0.014), 0.012)], 200, 0.012, 3), leather))
for s in (-1, 1):
    body.append(paint(box((s * 0.085, 1.045, 0.352), (0.014, 0.115, 0.007), 0.004, (0.06, 0, 0)), leather))
    body.append(paint(box((s * 0.085, 1.015, 0.361), (0.020, 0.016, 0.006), 0.003), metal))
roll = loft([[-0.235, 0.050, 0.050, 0, 0], [-0.225, 0.066, 0.066, 0, 0], [0.225, 0.066, 0.066, 0, 0], [0.235, 0.050, 0.050, 0, 0]], 12)
roll.data.transform(Matrix.Translation(vec((0, 0.865, 0.262))) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
body.append(paint(roll, wool))
for s in (-1, 1):
    band = loft([[-0.016, 0.071, 0.071, 0, 0], [0.016, 0.071, 0.071, 0, 0]], 12)
    band.data.transform(Matrix.Translation(vec((s * 0.12, 0.865, 0.262))) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
    body.append(paint(band, leather))
for piece in body[bag_from:]:
    piece.data.transform(Matrix.Translation(vec((0, BAG_RISE, 0))))
part('sac', (0, 0, 0), body)

# --- Membres ---
for s in (-1, 1):
    side = 'g' if s < 0 else 'd'
    # Haut du bras, puis avant-bras : une boule de tissu commune au coude, où l'un tourne dans l'autre.
    sleeve = fuse([ball((-s * 0.02, -0.025, 0), (0.090, 0.088, 0.092)), ball((0, -ELBOW, 0.002), (0.070, 0.072, 0.074)),
                   loft([[-ELBOW, 0.066, 0.070, 0, 0.002], [-0.20, 0.076, 0.082, 0, 0.002], [-0.10, 0.085, 0.092, 0, 0.004], [0.03, 0.080, 0.088, -s * 0.01, 0]])], 240, 0.013, 3)
    part('bras_' + side, (s * 0.305, 1.375, 0), [paint(sleeve, tunic)])
    down = lambda y: y + ELBOW # cotes prises depuis l'épaule
    cuff = fuse([ball((0, 0, 0.002), (0.069, 0.071, 0.073)), loft([[down(-0.325), 0.072, 0.080, 0, -0.008], [0, 0.066, 0.070, 0, 0.0]])], 130, 0.012, 2)
    arm = [paint(cuff, tunic), paint(loft([[down(-0.335), 0.077, 0.085, 0, -0.009], [down(-0.308), 0.076, 0.084, 0, -0.008]], 14), trim)]
    arm.append(paint(loft([[down(-0.475), 0.048, 0.053, 0, -0.022], [down(-0.40), 0.058, 0.064, 0, -0.016], [down(-0.30), 0.064, 0.071, 0, -0.008]], 12), leather))
    for y, r in ((-0.355, 0.065), (-0.395, 0.063), (-0.435, 0.059)): # lanières
        arm.append(paint(loft([[down(y) - 0.009, r, r + 0.006, 0, -0.014], [down(y) + 0.009, r + 0.002, r + 0.008, 0, -0.014]], 12), pale))
    arm.append(paint(ball((0, down(-0.482), -0.024), (0.034, 0.034, 0.038), detail=2), skin)) # poignet
    part('avant_bras_' + side, (s * 0.305, 1.375 - ELBOW, 0), arm)
    leg = [paint(fuse([loft([[-0.44, 0.077, 0.084, 0, 0], [-0.30, 0.088, 0.096, 0, 0.004], [-0.12, 0.096, 0.104, 0, 0.004], [0.03, 0.074, 0.082, -s * 0.012, 0]])], 150, 0.016, 2), pants)]
    leg.append(paint(fuse([ball((0, -0.415, -0.012), (0.082, 0.062, 0.088))], 80, 0.014, 1), pants))
    part('cuisse_' + side, (s * 0.115, 0.82, 0), leg)
    shin = [paint(loft([[-0.17, 0.072, 0.078, 0, 0.010], [-0.08, 0.080, 0.088, 0, 0.012], [0.02, 0.074, 0.082, 0, 0.0]], 12), pants)]
    shin.append(paint(fuse([loft([[ANKLE, 0.062, 0.070, 0, 0.008], [-0.30, 0.066, 0.074, 0, 0.010], [-0.13, 0.090, 0.098, 0, 0.012]]),
                            ball((0, ANKLE, 0.008), (0.066, 0.062, 0.074))], 170, 0.012, 2), leather))
    shin.append(paint(loft([[-0.185, 0.108, 0.116, 0, 0.012], [-0.115, 0.100, 0.108, 0, 0.012], [-0.105, 0.088, 0.096, 0, 0.012]], 14), pale))
    for y in (-0.245, -0.31):
        shin.append(paint(loft([[y - 0.010, 0.081 + (y + 0.27) * 0.12, 0.089 + (y + 0.27) * 0.12, 0, 0.011], [y + 0.010, 0.082 + (y + 0.27) * 0.12, 0.090 + (y + 0.27) * 0.12, 0, 0.011]], 12), pale))
    part('tibia_' + side, (s * 0.115, 0.41, 0), shin)
    # Le pied tourne à la cheville ; cotes toujours prises depuis le genou.
    foot = [paint(fuse([ball((0, ANKLE, 0.008), (0.066, 0.062, 0.074)), loft([[-0.40, 0.066, 0.076, 0, 0.010], [ANKLE, 0.064, 0.072, 0, 0.008]]),
                        ball((0, -0.372, -0.050), (0.068, 0.050, 0.125)), ball((0, -0.385, -0.120), (0.062, 0.036, 0.062))], 220, 0.012, 3), leather)]
    foot.append(paint(loft([[-0.412, 0.070, 0.150, 0, -0.045], [-0.392, 0.074, 0.156, 0, -0.045]], 14), dark))
    part('pied_' + side, (s * 0.115, 0.41, 0), foot)


# --- Poing fermé sur une poignée posée à l'origine, le long de z (repère des armes) ---
for m, name in ((1, 'poing'), (-1, 'poing_g')):
    hold = [paint(fuse([ball((-m * 0.030, -0.006, 0.004), (0.036, 0.050, 0.050)), ball((-m * 0.052, -0.012, 0.018), (0.034, 0.040, 0.040))], 150, 0.007, 2), skin)]
    for k in range(4): # doigts repliés, l'un contre l'autre
        z = -0.040 + k * 0.0265
        r = 0.0145 - 0.001 * abs(k - 1)
        arc = [(-0.036, 0.040), (-0.008, 0.044), (0.022, 0.032), (0.034, 0.004), (0.026, -0.024), (0.002, -0.034)]
        hold.append(paint(fuse([ball((m * x, y, z), (r, r, r), detail=2) for a, b in zip(arc, arc[1:]) for f in (0, 0.5) for x, y in [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)]], 80, 0.006, 1), skin))
    hold.append(paint(fuse([ball((m * (-0.030 + 0.012 * k), 0.034 + 0.008 * math.sin(k), -0.050 - 0.003 * k), (0.017, 0.015, 0.015), detail=2) for k in range(4)], 70, 0.006, 1), skin))
    part(name, (0, 0, 0), hold)

total = 0
for ob in parts:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
unwrap(parts)
bake(parts, 1024, OUT + '/corps.png')
export(parts, OUT + '/corps.glb')
