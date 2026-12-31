# gros plan des mains, sans le decor
from scene import *
S,f,g=build(); cycles(560,560,16); world((.62,.66,.7)); sun((.9,.3,-.4),3,.02,(1,.95,.85)); h=g.G['hand_d']@Vector((.3,.01,.80)); print('##',h)
dg=bpy.context.evaluated_depsgraph_get()
for x,y in((.1,4.4),(.2,4.4),(.3,4.4),(.4,4.4),(.2,4.5),(.3,4.3),(.3,4.5)):
    r=bpy.context.scene.ray_cast(dg,(x,y,2.4),(0,0,-1)); print('##',x,y,r[1].z,r[4] and r[4].name)
V=[((1.6,-1.7,.55),h,85),((1.3,.5,.9),h,75),((.2,-1.2,1.3),h,75),((3.4,-3.2,.5),h-Vector((0,0,.4)),62),((-1.0,-1.2,1.1),Vector((.25,4.35,1.85)),60),((2.4,-.4,.7),f.G['hand_d']@Vector((.3,0,.8)),60)]
for i,(d,a,l) in enumerate(V):
    if bpy.context.scene.camera: bpy.data.objects.remove(bpy.context.scene.camera)
    cam(Vector(a)+Vector(d),a,l); shot(f'o/g{i}.png')
import cv2; a=[cv2.imread(f'o/g{i}.png') for i in range(6)]; cv2.imwrite('o/y.png',np.vstack([np.hstack(a[:3]),np.hstack(a[3:])]))
