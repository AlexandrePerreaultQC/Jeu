# les deux amis de dos, sans le decor
from scene import *
S,f,g=build(); cycles(520,700,12); world((.62,.66,.7)); sun((.9,.3,-.4),3,.02,(1,.95,.85)); h=g.G['hand_d']@Vector((.3,.01,.80)); print('##',h)
import cv2; I=[]
for i,d in enumerate([(4.6,-5.2,.6),(0,-6,.8),(6,0,.5)]):
    if bpy.context.scene.camera: bpy.data.objects.remove(bpy.context.scene.camera)
    a=Vector((-.1,3.95,1.45)); cam(a+Vector(d),a,85); shot(f'o/d{i}.png'); I.append(cv2.imread(f'o/d{i}.png'))
import numpy as np; cv2.imwrite('o/y.png',np.hstack(I))
