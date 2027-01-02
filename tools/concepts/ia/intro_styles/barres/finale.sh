# retouche des derniers bouts d'ailes derriere le mat, puis mise en page : bash barre/finale.sh <dossier de sortie>
cd ~/w; D=$1; v/bin/python - $D <<'P'
import cv2,numpy as np,sys
a=cv2.imread('r/g4/d.png'); P=np.array([(172,238),(285,234),(415,254),(520,262),(640,236),(725,205),(728,384),(600,396),(480,404),(400,436),(330,398),(250,366),(172,330)])/8+[2070,1355]
m=np.zeros(a.shape[:2],'u1'); cv2.fillPoly(m,[np.round(P*16).astype(int)],255,cv2.LINE_AA,4); k=(m/255.)[...,None]; a=(a*(1-k)+a[1355+56,2070+75].astype(float)*k).astype('u1'); cv2.imwrite('r/g4/d2.png',a); cv2.imwrite('o/y.png',cv2.resize(a[1280:1500,1950:2290],None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC))
b=cv2.resize(a,(2560,1440),interpolation=cv2.INTER_AREA); cv2.imwrite(f'{sys.argv[1]}/image-chargement-2.jpg',b,[1,94]); cv2.imwrite('barre/fond.jpg',b,[1,96])
P
rm -rf barre/g; node barre/photo1.js finale & node barre/photo1.js film & wait
v/bin/python -c "import cv2; cv2.imwrite('$D/page-de-chargement.jpg',cv2.imread('barre/t62.png'),[1,94])"
ffmpeg -v error -y -framerate 24 -i barre/g/%04d.jpg -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart $D/page-en-mouvement.mp4
