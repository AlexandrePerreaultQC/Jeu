# python charge_fin.py <dossier> <largeur> <cadrages> : finition de charge.py ; brume un peu plus claire que dans le film, pour lire le chateau
import sys,cv2,numpy as np,post,post34
D,w=sys.argv[1],int(sys.argv[2]); b0=post34.brume
post34.brume=lambda c,dist,dr,cam,st,dens,H,col,W,ncol,base: b0(c,dist,dr,cam,st,dens*.62,H,col,[(d,h,a*.86,s) for d,h,a,s in W],ncol,base)
post34.GOELANDS=[(.795,.27,1.5),(.845,.21,1.1),(.875,.30,.8),(.76,.35,.7),(.90,.17,.9),(.735,.40,.5)]
for k in sys.argv[3:]: post.SRC=f'{D}/{k}.exr'; post.CAMF=f'{D}/{k}.json'; post.TPS=5.; cv2.imwrite(f'{D}/{k}.png',(np.clip(post34.st3(w),0,1)*255+.5).astype('u1')[...,::-1])
