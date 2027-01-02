# python charge.py <largeur> <echantillons> <dossier> <cadrage...> : image de la page de chargement, le drakkar de l'intro vu de dehors, face a l'ile
import sys,json,time
W_,SP,DOS,VUES=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],sys.argv[4:]
sys.argv=['style.py','3',str(W_),str(SP)]; exec(open('style.py').read().split("f=os.path.abspath(f'r/")[0])
from scene import *
import scene as SC
VUE={ # position, visee, focale, roulis et tangage du bateau
 'a':((9.5,-10.5,2.2),(-2.2,8.,4.6),30,-3,-1.5),
 'b':((7.0,-14.5,3.4),(-3.4,8.,4.9),32,-3,-1.5),
 'c':((12.5,-7.0,1.7),(-3.5,9.,4.5),30,-3,-2),
 'e':((11.6,-12.4,2.5),(1.6,4.9,3.95),34,-4,-2.5),
 'f':((12.6,-11.2,1.9),(2.2,5.9,3.35),33,-4,-3),
 'h':((11.6,-12.4,2.5),(1.25,4.9,3.42),32,-4,-2.5),
 'g':((10.8,-13.4,3.6),(.9,4.,4.7),34,-4,-2.5),
 'd':((4.5,-17.,5.2),(-3.2,8.,4.9),36,-3,-1.5)}
mer=grp['eau'][0]; m_=mer.data.materials[0]; bpy.data.objects.remove(mer)
pont=bpy.data.objects.new('pont',None); sc.collection.objects.link(pont)
for k in('bateau','heros','ami'):
    for o in grp[k]: o.parent=pont
for o in grp['terre']+grp['arbres']:   # l'ilot de droite, coupe par le bord de l'image
    if o.name.startswith(('ecueil0','ecueil1')) or (o in grp['arbres'] and math.hypot(o.matrix_world.translation.x-30,o.matrix_world.translation.y-205)<50): o.hide_render=True
cycles(W_,W_*9//16,SP); sc.render.film_transparent=True; sc.cycles.max_bounces=3; sc.cycles.transparent_max_bounces=8; sc.cycles.sample_clamp_indirect=4; sc.cycles.sample_clamp_direct=8; sc.view_settings.view_transform='Standard'
v=bpy.context.view_layer; v.use_pass_position=v.use_pass_normal=v.use_pass_diffuse_color=v.use_pass_object_index=v.use_pass_material_index=v.use_pass_ambient_occlusion=True
for i,m in enumerate(sorted(bpy.data.materials,key=lambda m:m.name)): m.pass_index=i+1
s_=sc.render.image_settings; s_.media_type='MULTI_LAYER_IMAGE'; s_.file_format='OPEN_EXR_MULTILAYER'; s_.color_depth='32'; os.makedirs(DOS,exist_ok=True); mer=None
for k in VUES:
    t0=time.time(); p,a,l,ro,ta=VUE[k]; p,a=Vector(p),Vector(a); SC.CAM,SC.AT=p,a
    if mer: bpy.data.objects.remove(mer)
    n,q=(1400,1700) if W_>1300 else (620,760); mer=SC.sea(m_,1.15,n,q,t=5.); mer.pass_index=4
    pont.matrix_world=rot('Y',ro)@rot('X',-ta); CAMO.location=p; CAMO.data.lens=l; CAMO.rotation_euler=(a-p).to_track_quat('-Z','Y').to_euler(); bpy.context.view_layer.update()
    sc.render.filepath=os.path.abspath(f'{DOS}/{k}.exr'); bpy.ops.render.render(write_still=True); Mw=CAMO.matrix_world
    json.dump({'t':5.,'cam':list(Mw.translation),'R':[list(r) for r in Mw.to_3x3()],'lens':CAMO.data.lens,'lan':list(pont.matrix_world@Vector((0,5.18,2.25)))},open(f'{DOS}/{k}.json','w')); print('IMG',k,round(time.time()-t0,1),flush=True)
