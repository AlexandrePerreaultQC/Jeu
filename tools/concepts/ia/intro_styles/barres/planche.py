import cv2,numpy as np,sys
D=sys.argv[1]; N=['1-givre','2-tresse','3-traversee','4-epee']; I=[cv2.imread(f'barre/{i+1}.png') for i in range(4)]
for n,i in zip(N,I): cv2.imwrite(f'{D}/barre-{n}.jpg',i,[1,93])
S=[cv2.resize(i,(1280,720),interpolation=cv2.INTER_AREA) for i in I]
for k,s in enumerate(S):
    for c,e in(((25,20,15),12),((235,245,250),4)): cv2.putText(s,str(k+1),(22,62),cv2.FONT_HERSHEY_DUPLEX,1.9,c,e,cv2.LINE_AA)
g=np.full((1452,2572,3),20,'u1'); g[:720,:1280]=S[0]; g[:720,1292:]=S[1]; g[732:,:1280]=S[2]; g[732:,1292:]=S[3]; cv2.imwrite(f'{D}/0-les-quatre-barres.jpg',g,[1,92])
