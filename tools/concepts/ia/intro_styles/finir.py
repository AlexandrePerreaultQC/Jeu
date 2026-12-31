# python finir.py <dossier> <largeur> <reste> <modulo> <derniere image> : ciel, brume et encre, a mesure que les images arrivent
import sys,os,time,cv2,numpy as np,json
cv2.setNumThreads(1); import post,post34
D,w,k,n,N=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]); PAS=int(sys.argv[6]) if len(sys.argv)>6 else 1; F=[i for i in range(0,N,PAS)][k::n]
for i in F:
    j=f'{D}/{i:04d}.json'; o=f'{D}/{i:04d}.png'
    if os.path.exists(o): continue
    while not os.path.exists(j): time.sleep(.5)
    time.sleep(.1); t0=time.time(); post.SRC=f'{D}/{i:04d}.exr'; post.CAMF=j; post.TPS=json.load(open(j))['t']; im=post34.st3(w); cv2.imwrite(o,(np.clip(im,0,1)*255+.5).astype('u1')[...,::-1]); os.remove(post.SRC); print('FINI',i,round(time.time()-t0,1),flush=True)
