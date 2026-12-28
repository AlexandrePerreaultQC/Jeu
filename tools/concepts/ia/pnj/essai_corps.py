"""Essai rapide des corps : argile."""
from atelier import *
import membres as C
fresh()
f = C.tronc(femme=CHOICE == 2, ventre=0.8 if CHOICE == 3 else 0)
a = f.object('tronc', 'x', 6000)
b = C.bras().object('bras', 'x', 1500); L.place(b, SHOULDER)
c = C.avant_bras().object('avant', 'x', 1500); L.place(c, SHOULDER + ELBOW)
h, marks = C.poing()
d = h.object('poing', 'x', 3000)
L.place(d, SHOULDER + ELBOW + HAND, matrix=np.array([[0, 0, 1.0], [-1, 0, 0], [0, -1, 0]]).T if False else np.array([[0.0, 1, 0], [-1, 0, 0], [0, 0, 1]]))
t = C.cuisse().object('cuisse', 'x', 1500); L.place(t, HIP)
s = C.tibia().object('tibia', 'x', 1500); L.place(s, HIP + KNEE)
p = C.pied().object('pied', 'x', 2000); L.place(p, HIP + KNEE)
say('maille')
if CHOICE == 1:
    clay(DEST + '/corps%d.png' % CHOICE, views=((0.45, 0.10), (1.55, 0.05), (2.7, 0.1)), target=(0.05, 0.80, 0), radius=0.86, size=(420, 560), samples=8)
    L.place(d, (0, 0, 0))
    e = h.object('poing2', 'x', 3500)
    import bpy
    clay(DEST + '/poing.png', [e], views=((0.6, 0.3), (2.2, 0.3), (3.9, 0.3), (1.6, -0.9), (1.0, 1.2)), target=(-0.02, 0.0, 0), radius=0.085, size=(420, 420), samples=10)
    g = C.pied().object('pied2', 'x', 2500)
    clay(DEST + "/pied.png", [g], views=((0.6, 0.3), (1.57, 0.1), (2.8, 0.3)), target=(0, -0.34, -0.05), radius=0.17, size=(420, 420), samples=8)
else:
    clay(DEST + '/corps%d.png' % CHOICE, views=((0.45, 0.10), (1.55, 0.05), (2.7, 0.1)), target=(0.05, 0.80, 0), radius=0.86, size=(420, 560), samples=8)
