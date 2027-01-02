# main posee, sculptee avec l'atelier des habitants : une fois, rangee dans main.npz
import sys,os; ICI=os.path.dirname(os.path.abspath(__file__)); H='/home/user/Jeu/tools/concepts/ia/habitants'; sys.path[:0]=[H,'/home/user/Jeu/tools/blender','/home/user/Jeu/tools/concepts/ia','/home/user/Jeu/tools/concepts/ia/troll']; os.chdir(H)
import bpy, bmesh
import anatomie as A, numpy as np, bpy
G=A.GESTURES
G['posee']={'index':(20,20,10,-6),'majeur':(24,22,12,-1),'annulaire':(27,24,12,4),'auriculaire':(29,24,12,10),'pouce':'ouvert','wrist':0}
f,_=A.hand('posee',size=1.0,bulk=1.02,age=.35); o=f.object('main','derme_main',2600)
V=np.array([v.co for v in o.data.vertices]); F=[tuple(p.vertices) for p in o.data.polygons]; print('##',V.min(0),V.max(0),len(V),len(F),{len(x) for x in F})
np.savez(os.path.join(ICI,'main.npz'),V=V,F=np.array([x if len(x)==4 else x+(x[2],) for x in F]))
