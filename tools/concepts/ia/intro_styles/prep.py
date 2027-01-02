from scene import *
import time; t=time.time()
S,f,g=build(); print('perso',time.time()-t); surroundings(S); print('decor',time.time()-t)
for i,(k,v) in enumerate(S.items()):
    for o in v: o.pass_index=i+1; o['groupe']=k
print('GROUPES',{k:i+1 for i,k in enumerate(S)})
for k in('heros','ami'):
    for o in S[k]:
        P=np.array([v.co for v in o.data.vertices]); print(k,o.name,P.min(0).round(2),P.max(0).round(2))
cam(CAM,AT,LENS); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('base.blend'))
cycles(960,540,10); world((.55,.6,.66)); sun((.9,.3,-.4),3,.02,(1,.9,.75)); shot('o/s.png'); print('fin',time.time()-t)
