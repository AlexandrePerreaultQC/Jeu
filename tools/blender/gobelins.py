"""Les gobelins des grottes (src/view/goblin_view.gd), une pièce par os ou par coiffure.
python gobelins.py <dossier>
Silhouette à nous : petit et voûté, grosse tête basse, longues oreilles tombantes, nez en
lame, bras trop longs et pieds nus. Peau et tunique peintes en gris, teintées par le jeu."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from forme import *
import forme

forme.ALONE = False # un seul corps assemblé : la tête ombre le buste

OUT = os.path.abspath(sys.argv[1])
clear()
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
GREY = (C(104, 104, 104), C(152, 152, 152))
skin = matter('peau', C(98, 96, 94), C(150, 148, 146), 16, fine=60, grain=0.45, ao=1.4)
shade = matter('peau_sombre', C(72, 70, 68), C(110, 108, 106), 16, fine=60, grain=0.45, ao=1.4)
inner = matter('oreille', C(150, 86, 74), C(186, 112, 96), 20, grain=0.35)
cloth = matter('tunique', *GREY, 9, weave=0.14, grain=0.4, ao=1.4)
rag = matter('chaperon', C(84, 84, 84), C(128, 128, 128), 9, weave=0.14, grain=0.4, ao=1.4)
hide = matter('peau_de_bete', C(58, 40, 26), C(112, 82, 56), 24, (2, 2, 0.5), grain=0.55, ao=1.5)
rope = matter('corde', C(112, 90, 54), C(168, 142, 94), 50, grain=0.5)
bone = matter('os', C(150, 136, 102), C(220, 208, 174), 16, grain=0.4, ao=1.3)
iron = matter('metal_rouille', C(62, 48, 40), C(112, 92, 76), 14, grain=0.55, ao=1.5)
hair = matter('crin_noir', C(22, 18, 16), C(52, 42, 36), 40, (4, 4, 0.4), grain=0.4)
eye = matter('lueur_oeil', C(232, 180, 36), C(255, 208, 64), 30, ao=0.1)
dark = matter('noir', C(30, 14, 12), C(48, 24, 20), 20)
parts = []


def part(name, pieces, angle=50):
    ob = join(pieces, name)
    soft(ob, angle)
    parts.append(ob)


def slab(corners, thick, material):
    """Plaque entre quatre ou trois coins, épaisse le long de z."""
    n = len(corners)
    verts = [(x, y, z - thick) for x, y, z in corners] + [(x, y, z + thick) for x, y, z in corners]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, (k + 1) % n, (k + 1) % n + n, k + n) for k in range(n)]
    return paint(mesh('plaque', verts, faces), material)


def rings(list_, seg=18, wave=0.0, waves=9):
    """[y, demi-largeur, demi-profondeur, z]"""
    return loft([[y, a, b, 0, z] for y, a, b, z in list_], seg, wave, waves)


# --- Buste (repère du modèle, hanches à 0,82) : ventre en avant, bosse au dos ---
belly = fuse([rings([[0.72, 0.20, 0.17, 0.0], [0.90, 0.255, 0.225, -0.035], [1.10, 0.235, 0.19, -0.01],
                     [1.30, 0.265, 0.17, 0.03], [1.43, 0.20, 0.14, 0.02], [1.50, 0.10, 0.09, -0.04]]),
              ball((0, 1.32, 0.13), (0.23, 0.17, 0.14)), ball((0, 1.47, -0.07), (0.10, 0.09, 0.10))], 620, 0.013, 3)
body = [paint(belly, skin)]
body.append(paint(rings([[0.56, 0.255, 0.215, 0.0], [0.70, 0.238, 0.208, 0.0], [0.86, 0.266, 0.238, -0.032]], 36, 0.06, 9), rag))
body.append(slab([(-0.125, 0.46, -0.235), (0.105, 0.50, -0.235), (0.10, 0.86, -0.268), (-0.13, 0.86, -0.268)], 0.012, cloth))
for y in (0.835, 0.868): # ceinture de corde
    body.append(paint(rings([[y - 0.016, 0.268, 0.242, -0.032], [y, 0.278, 0.252, -0.033], [y + 0.016, 0.268, 0.242, -0.034]], 22), rope))
body.append(paint(ball((0.09, 0.85, -0.282), (0.030, 0.030, 0.022), detail=2), rope))
for s in (-1, 1): # gilet dépareillé
    d = 0.02 * s
    front = [(s * 0.085, 0.93, -0.268), (s * 0.245, 0.95 + d, -0.215), (s * 0.255, 1.43, -0.125), (s * 0.090, 1.45 + d, -0.165)]
    back = [(s * 0.02, 0.92 + d, 0.235), (s * 0.245, 0.94, 0.20), (s * 0.255, 1.43, 0.215), (s * 0.03, 1.46, 0.262)]
    body.append(slab(front, 0.013, cloth))
    body.append(slab(back, 0.018, cloth))
    body.append(paint(fuse(chain([[s * 0.165, 1.44, -0.14, 0.085, 0.035, 0.03], [s * 0.19, 1.50, 0.03, 0.085, 0.035, 0.07], [s * 0.14, 1.46, 0.20, 0.12, 0.05, 0.05]], 5), 100, 0.012, 2), cloth))
for k in range(5): # collier de dents
    x = (k - 2) * 0.052
    body.append(paint(spike((x, 1.385 + 0.012 * abs(k - 2), -0.182), (x * 1.1, 1.300 + 0.016 * abs(k - 2), -0.215), 0.019, 5), bone))
part('gobelin_torse', body)

# --- Tête (repère du modèle) : crâne large et plat, mâchoire en avant ---
at = lambda x, y, z: (x, 1.49 + y, -0.12 + z)
skull = fuse([ball(at(0, 0.0, 0.0), (0.225, 0.172, 0.205)), ball(at(0, 0.075, -0.150), (0.185, 0.042, 0.062)),
              ball(at(0, -0.095, -0.055), (0.175, 0.088, 0.170)), ball(at(0, -0.135, -0.135), (0.105, 0.050, 0.085)),
              ball(at(0.135, -0.030, -0.120), (0.065, 0.050, 0.070)), ball(at(-0.135, -0.030, -0.120), (0.065, 0.050, 0.070))], 760, 0.010, 2)
head = [paint(skull, skin)]
nose = [(0, 0.045, -0.180), (0, 0.010, -0.270), (0, -0.040, -0.340), (0, -0.092, -0.405)]
head.append(paint(fuse(chain([[*at(*p), r, r * 1.25, r] for p, r in zip(nose, (0.042, 0.038, 0.025, 0.006))], 6), 150, 0.007, 2), skin))
for s in (-1, 1):
    head.append(paint(ball(at(s * 0.040, -0.040, -0.228), (0.030, 0.026, 0.030), detail=2), skin)) # narines
    head.append(paint(ball(at(s * 0.098, 0.022, -0.190), (0.050, 0.038, 0.030), (0, 0, s * 0.25), detail=2), eye))
    head.append(paint(ball(at(s * 0.090, 0.020, -0.219), (0.012, 0.030, 0.008), detail=2), dark))
    head.append(paint(fuse(chain([[*at(s * 0.030, 0.052, -0.215), 0.022, 0.018, 0.020], [*at(s * 0.105, 0.074, -0.210), 0.030, 0.022, 0.026], [*at(s * 0.185, 0.092, -0.165), 0.014, 0.014, 0.016]], 6), 80, 0.007, 1), shade))
    head.append(paint(spike(at(s * 0.070, -0.135, -0.205), at(s * 0.082, -0.052, -0.232), 0.020, 5), bone)) # crocs
    # Oreilles : longues, de côté, la pointe qui retombe.
    ear = chain([[*at(s * 0.185, 0.020, 0.0), 0.050, 0.085, 0.028], [*at(s * 0.300, 0.055, 0.045), 0.070, 0.072, 0.020],
                 [*at(s * 0.420, 0.040, 0.085), 0.070, 0.048, 0.017], [*at(s * 0.565, -0.070, 0.120), 0.014, 0.014, 0.009]], 7)
    head.append(paint(fuse(ear, 260, 0.009, 1), skin))
    pink = chain([[*at(s * 0.215, 0.025, -0.020), 0.030, 0.045, 0.012], [*at(s * 0.330, 0.050, 0.025), 0.048, 0.042, 0.010], [*at(s * 0.450, 0.015, 0.078), 0.022, 0.018, 0.008]], 7)
    head.append(paint(fuse(pink, 100, 0.007, 1), inner))
head.append(paint(ball(at(0, -0.092, -0.212), (0.112, 0.014, 0.022), detail=2), dark)) # bouche
part('gobelin_tete', head)

# --- Coiffures ---
tufts = [spike(at(dx, 0.135 - 0.02 * k, -0.07 + 0.07 * k), at(dx * 2.2, 0.275 - 0.035 * k, -0.06 + 0.10 * k), 0.034, 5) for k in range(4) for dx in (-0.014, 0.014)]
part('gobelin_crete', [paint(join(tufts, 'crete'), hair)])
wrap = fuse([loft([[1.565, 0.238, 0.213, 0, -0.12], [1.625, 0.212, 0.192, 0, -0.12], [1.69, 0.10, 0.10, 0, -0.095]], 20),
             ball(at(0.06, 0.10, 0.20), (0.05, 0.045, 0.045))], 240, 0.012, 2)
part('gobelin_chiffon', [paint(wrap, cloth), slab([at(0.035, 0.10, 0.215), at(0.095, 0.11, 0.215), at(0.13, -0.14, 0.27), at(0.06, -0.11, 0.27)], 0.008, cloth)])
pot = [paint(loft([[1.56, 0.252, 0.242, 0.0, -0.11], [1.66, 0.236, 0.228, -0.012, -0.11], [1.74, 0.200, 0.195, -0.022, -0.11], [1.765, 0.11, 0.11, -0.025, -0.11]], 11), iron),
       paint(loft([[1.548, 0.276, 0.266, 0.001, -0.11], [1.578, 0.272, 0.262, -0.002, -0.11]], 11), iron)]
pot.append(paint(fuse(chain([[0.235, 1.63, -0.11, 0.018, 0.018, 0.018], [0.33, 1.65, -0.11, 0.018, 0.018, 0.018], [0.34, 1.56, -0.11, 0.018, 0.018, 0.018]], 6), 60, 0.008, 1), iron)) # queue
part('gobelin_marmite', pot, 30)
crown = [paint(loft([[1.575, 0.232, 0.208, 0, -0.12], [1.630, 0.220, 0.196, 0, -0.12]], 20), hide)]
for k in range(9):
    a = math.tau * k / 9 - math.pi / 2
    foot = (math.cos(a) * 0.205, 1.615, -0.12 + math.sin(a) * 0.182)
    high = 0.22 if k % 2 == 0 else 0.13
    crown.append(paint(spike(foot, (foot[0] * 1.22, 1.615 + high, -0.12 + (foot[2] + 0.12) * 1.22), 0.032, 6), bone))
part('gobelin_couronne', crown)

# --- Le chef : épaulières d'os et cape de peau ---
chief = []
for s in (-1, 1):
    chief.append(paint(fuse([ball((s * 0.33, 1.455, 0.02), (0.150, 0.100, 0.165))], 160, 0.012, 2), bone))
    for k in range(3):
        z = 0.11 - 0.11 * k
        chief.append(paint(spike((s * 0.36, 1.50, z), (s * 0.49, 1.645, z), 0.038, 6), bone))
cape = []
for y, half, z in ((1.46, 0.26, 0.275), (1.10, 0.31, 0.30), (0.80, 0.33, 0.33), (0.46, 0.34, 0.34)):
    cape.append((y, half, z))
for (y0, w0, z0), (y1, w1, z1) in zip(cape, cape[1:]):
    chief.append(slab([(-w1, y1, z1), (w1, y1, z1), (w0, y0, z0), (-w0, y0, z0)], 0.016, hide))
chief += [paint(spike((x, 0.49, 0.34), (x * 1.05, 0.34, 0.35), 0.06, 4), hide) for x in (-0.27, -0.13, 0.01, 0.15, 0.28)]
part('gobelin_chef', chief)

# --- Membres ---
ELBOW = 0.28
for s in (-1, 1):
    side = 'g' if s < 0 else 'd'
    # Haut du bras, puis avant-bras autour du coude (goblin_view.gd, ELBOW).
    arm = fuse(chain([[0, 0.02, 0.0, 0.074, 0.070, 0.078], [0, -0.14, 0.0, 0.050, 0.060, 0.054], [0, -ELBOW, 0.0, 0.060, 0.058, 0.064]], 5), 150, 0.010, 2)
    part('gobelin_bras_' + side, [paint(arm, skin)])
    down = lambda y: y + ELBOW
    arm = fuse(chain([[0, 0, 0.0, 0.060, 0.058, 0.064], [0, down(-0.43), 0.0, 0.058, 0.066, 0.062], [0, down(-0.56), -0.012, 0.032, 0.036, 0.038]], 5), 170, 0.010, 2)
    pieces = [paint(arm, skin), paint(loft([[down(-0.485), 0.056, 0.060, 0, -0.005], [down(-0.345), 0.069, 0.073, 0, 0.0]], 12), hide)]
    for y in (-0.375, -0.455):
        r = 0.069 + (y + 0.345) * 0.09
        pieces.append(paint(loft([[down(y) - 0.010, r + 0.004, r + 0.008, 0, -0.002], [down(y) + 0.010, r + 0.004, r + 0.008, 0, -0.002]], 12), rope))
    if s < 0: # la main gauche, ouverte et griffue ; la droite tient l'arme : pièce à part
        pieces.append(paint(fuse([ball((0, down(-0.610), -0.014), (0.046, 0.068, 0.062))] + [ball((0.012, down(-0.672), -0.052 + 0.034 * k), (0.018, 0.045, 0.017)) for k in range(3)], 180, 0.007, 1), shade))
        pieces += [paint(spike((0.012, down(-0.705), -0.052 + 0.034 * k), (0.022, down(-0.752), -0.064 + 0.034 * k), 0.012, 4), bone) for k in range(3)]
    part('gobelin_avant_bras_' + side, pieces)
    thigh = fuse([loft([[-0.44, 0.056, 0.062, 0, -0.022], [-0.22, 0.086, 0.096, 0, -0.022], [0.02, 0.094, 0.104, -s * 0.008, 0]])], 130, 0.014, 2)
    part('gobelin_cuisse_' + side, [paint(thigh, shade)])
    shin = fuse([loft([[-0.39, 0.040, 0.045, 0, 0.030], [-0.20, 0.062, 0.072, 0, 0.032], [0.02, 0.056, 0.062, 0, 0]]), ball((0, -0.01, -0.02), (0.062, 0.055, 0.066))], 150, 0.012, 2)
    foot = fuse([ball((0, -0.385, -0.02), (0.072, 0.034, 0.105)), ball((0, -0.37, 0.035), (0.050, 0.045, 0.055))]
                + [ball(((k - 1) * 0.060, -0.392, -0.160 - 0.02 * (k == 1)), (0.028, 0.024, 0.065)) for k in range(3)], 220, 0.008, 1)
    claws = [spike(((k - 1) * 0.060, -0.392, -0.205 - 0.02 * (k == 1)), ((k - 1) * 0.068, -0.408, -0.270 - 0.02 * (k == 1)), 0.016, 4) for k in range(3)]
    part('gobelin_tibia_' + side, [paint(shin, shade)])
    part('gobelin_pied_' + side, [paint(foot, shade), paint(join(claws, 'griffes'), bone)])

# --- Poing fermé sur une poignée posée à l'origine, le long de z (repère des armes) ---
hold = [paint(fuse([ball((-0.034, -0.006, 0.004), (0.042, 0.058, 0.060))], 120, 0.007, 2), skin)]
for k in range(3):
    z = -0.038 + k * 0.038
    arc = [(-0.040, 0.046), (-0.006, 0.050), (0.028, 0.034), (0.038, 0.000), (0.024, -0.032)]
    hold.append(paint(fuse([ball((x, y, z), (0.018, 0.018, 0.018), detail=2) for a, b in zip(arc, arc[1:]) for f in (0, 0.5) for x, y in [(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)]], 80, 0.006, 1), skin))
    hold.append(paint(spike((0.024, -0.032, z), (-0.004, -0.052, z - 0.006), 0.012, 4), bone))
part('gobelin_poing', hold)

total = 0
for ob in parts:
    ob.data.calc_loop_triangles()
    total += len(ob.data.loop_triangles)
    print(ob.name, len(ob.data.loop_triangles))
print('triangles', total)
unwrap(parts)
bake(parts, 1024, OUT + '/gobelins.png', 16)
export(parts, OUT + '/gobelins.glb')
