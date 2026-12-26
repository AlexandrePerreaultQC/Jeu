"""Armes du style peint. python armes.py <dossier>
Mêmes prises et longueurs que src/view/loot_view.gd : la main est à l'origine, la lame vers -z.
On les modèle debout (lame vers y), puis on les couche."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forme import *

OUT = os.path.abspath(sys.argv[1])
clear()
C = lambda r, g, b: tuple(((v / 255) ** 2.2) for v in (r, g, b))
steel = matter('acier', C(150, 160, 172), C(206, 212, 218), 16, (1, 1, 0.25), fine=90, grain=0.35, ao=1.0)
groove = matter('gorge', C(96, 106, 120), C(136, 146, 158), 16, (1, 1, 0.25), fine=90, grain=0.35, ao=1.0)
brass = matter('laiton', C(140, 98, 42), C(206, 160, 82), 26, grain=0.35, ao=1.5)
grip = matter('cuir', C(48, 32, 24), C(92, 60, 40), 30, grain=0.4, ao=1.5)
gem = matter('pierre', C(22, 92, 98), C(52, 150, 150), 30, ao=0.8)


def blade(low, high, wide, thick):
    """Lame à arête : large au talon, gorge jusqu'aux deux tiers, pointe en ogive."""
    verts, faces = [], []
    rows = [(low, 1.0), (low + 0.03, 0.96), (low + (high - low) * 0.62, 0.84), (high - 0.15, 0.70), (high - 0.06, 0.42)]
    for y, w in rows:
        verts += [(-wide * w, y, 0), (-wide * 0.30 * w, y, thick), (wide * 0.30 * w, y, thick), (wide * w, y, 0), (wide * 0.30 * w, y, -thick), (-wide * 0.30 * w, y, -thick)]
    n = len(rows)
    for k in range(n - 1):
        for j in range(6):
            l = (j + 1) % 6
            faces.append((k * 6 + j, k * 6 + l, k * 6 + 6 + l, k * 6 + 6 + j))
    verts.append((0, high, 0))
    faces += [((n - 1) * 6 + j, (n - 1) * 6 + (j + 1) % 6, n * 6) for j in range(6)]
    return mesh('lame', verts, faces)


bits = [paint(blade(0.115, 1.15, 0.052, 0.0095), steel)]
for s in (-1, 1): # la gorge, sombre, au milieu de chaque plat
    bits.append(paint(box((0, 0.40, s * 0.0092), (0.0085, 0.27, 0.0016), 0.001), groove))
bits.append(paint(loft([[-0.20, 0.020, 0.018, 0, 0], [-0.10, 0.024, 0.021, 0, 0], [0.0, 0.022, 0.020, 0, 0], [0.09, 0.019, 0.018, 0, 0]], 12), grip))
for k in range(8): # lanière en spirale
    band = loft([[-0.006, 0.026, 0.024, 0, 0], [0.006, 0.026, 0.024, 0, 0]], 12)
    band.data.transform(Matrix.Translation(vec((0, -0.18 + k * 0.035, 0))) @ Euler((0, 0.22, 0)).to_matrix().to_4x4())
    bits.append(paint(band, grip))
guard = [ball((0, 0.098, 0), (0.040, 0.026, 0.026), detail=3)]
for s in (-1, 1): # quillons courbés vers la lame, bouts en goutte
    for k in range(9):
        f = k / 8
        guard.append(ball((s * (0.03 + 0.125 * f), 0.098 + 0.045 * f * f, 0), (0.019, 0.0165 - 0.004 * f, 0.0165 - 0.004 * f), detail=2))
    guard.append(ball((s * 0.166, 0.150, 0), (0.021, 0.024, 0.020), detail=2))
bits.append(paint(fuse(guard, 420, 0.005, 2), brass))
bits.append(paint(fuse([ball((0, -0.235, 0), (0.040, 0.040, 0.026)), loft([[-0.215, 0.022, 0.020, 0, 0], [-0.19, 0.024, 0.022, 0, 0]], 12)], 220, 0.005, 2), brass))
for s in (-1, 1):
    bits.append(paint(ball((0, -0.235, s * 0.022), (0.019, 0.019, 0.010), detail=2), gem))
sword = join(bits, 'epee')
sword.data.transform(Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))))
soft(sword, 32)
sword.data.calc_loop_triangles()
print('epee', len(sword.data.loop_triangles))
unwrap([sword])
bake([sword], 512, OUT + '/armes.png')
export([sword], OUT + '/armes.glb')
