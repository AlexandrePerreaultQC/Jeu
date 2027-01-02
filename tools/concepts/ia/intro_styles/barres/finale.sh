# mise en page de l'image finale : bash barre/finale.sh <dossier de sortie>
cd ~/w; D=$1; v/bin/python - $D <<'P'
import cv2,numpy as np,sys
a=cv2.imread('r/g4/d.png')
# derniers bouts d'ailes derriere le mat, remplis de la couleur de mer voisine (valable pour ce cadrage seulement)
for P,c in(([(20.5,24.5),(25.5,20.5),(31,25.5),(32.5,22),(35,22.5),(34,28),(45.5,39),(38,44),(31,43.5),(25,38)],(10,55)),([(85.5,27.5),(88,26.5),(99,30),(99.5,27),(102.5,27),(101.5,36),(104,39.3),(91.5,43.8)],(85,40)),([(118,22),(121,22),(130,27.8),(120.5,31.6)],(112,27))):
    m=np.zeros(a.shape[:2],'u1'); cv2.fillPoly(m,[np.round((np.array(P)+[1760,1360]-.5)*16).astype(int)],255,cv2.LINE_AA,4); k=(m/255.)[...,None]; a=(a*(1-k)+a[1360+c[1],1760+c[0]].astype(float)*k).astype('u1')
cv2.imwrite('o/y.png',cv2.resize(a[1300:1500,1660:2000],None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC))
b=cv2.resize(a,(2560,1440),interpolation=cv2.INTER_AREA); cv2.imwrite(f'{sys.argv[1]}/image-chargement-2.jpg',b,[1,94]); cv2.imwrite('barre/fond.jpg',b,[1,96])
P
rm -rf barre/g; node barre/photo1.js finale & node barre/photo1.js film & wait
v/bin/python -c "import cv2; cv2.imwrite('$D/page-de-chargement.jpg',cv2.imread('barre/t62.png'),[1,94])"
ffmpeg -v error -y -framerate 24 -i barre/g/%04d.jpg -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart $D/page-en-mouvement.mp4
