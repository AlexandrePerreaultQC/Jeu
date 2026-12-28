"""Essai rapide d'une tête : argile."""
from atelier import *
import visage as V
fresh()
v = V.Visage(0.0014, rides=0.6, machoire=1.05, bosse=0.5, arcade=1.2) if CHOICE == 1 else V.Visage(0.0014, femme=True, rides=0.1, levres=1.05) if CHOICE == 2 else V.Visage(0.0014, rides=1.0, joues=-0.8, crochu=1.0, nez=1.15, pommettes=1.3)
say('sculpté')
ob = v.skin()
bag = L.Kitbag()
v.eyes(bag)
eyes = bag.objects('yeux', 85)
say('maille')
clay(DEST + '/tete%d.png' % CHOICE, views=((0.40, 0.08), (0.0, 0.0), (1.50, 0.0)), target=(0, 1.62, 0), radius=0.17, size=(520, 560), samples=12)
