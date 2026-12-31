# python anim.py <largeur> <echantillons> <images par seconde> <dossier> [de] [a] [un sur]
import sys,json,time
W_,SP,FPS,DOS=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; A0=int(sys.argv[5]) if len(sys.argv)>5 else 0; A1=int(sys.argv[6]) if len(sys.argv)>6 else 8*FPS; PAS=int(sys.argv[7]) if len(sys.argv)>7 else 1
sys.argv=['style.py','3',str(W_),str(SP)]; exec(open('style.py').read().split("f=os.path.abspath(f'r/")[0])
from scene import *
import scene as SC, jeu, land
from post import ss as _ss
E3=lambda t:t
pont=bpy.data.objects.new('pont',None); sc.collection.objects.link(pont)
for k in('bateau','heros','ami'):
    for o in grp[k]: o.parent=pont
for o in sc.objects:
    if o.type=='LIGHT' and o.data.type=='POINT': o.parent=pont
co=lambda o,n='position':(lambda a:(o.data.attributes[n].data.foreach_get('vector',a),a.reshape(-1,3).copy())[1])(np.empty(len(o.data.vertices)*3,'f'))
def pose_co(o,P): o.data.vertices.foreach_set('co',P.astype('f').ravel()); o.data.update()
D={'a':{},'b':{}}; REP={'a':{},'b':{}}
for o in grp['heros']+grp['ami']:
    q,k=o['qui'],o['piece']; D[q][k]=o
    if 'repos' in o.data.attributes and k!='cape': P=co(o,'repos').astype(float); REP[q][k]=(P,{b:w for b,w in weights(k,P).items() if np.any(w)})
cape_=D['a'].pop('cape'); CP=co(cape_,'repos').astype(float); nu,nv=64,60; U_,V_=[a.ravel() for a in np.meshgrid(np.linspace(-1,1,nu),np.linspace(0,1,nv),indexing='ij')]; cr=np.hypot(CP[:,0],CP[:,1])[:,None]; rad=np.c_[CP[:,:2]/np.maximum(cr,.05),0*V_]
voile=[o for o in grp['bateau'] if 'voile' in o.name][0]; VP=co(voile).astype(float); coq=[o for o in grp['bateau'] if 'coque' in o.name][0]; KP=co(coq).astype(float)
lan=(np.abs(KP[:,0])<.105)&(KP[:,1]>5.03)&(KP[:,1]<5.31)&(KP[:,2]>2.05)&(KP[:,2]<2.665); PIV=np.array([0,5.165,2.665])
mer=grp['eau'][0]; n_,k_=(1000,1200) if W_>1300 else (620,760); m_=mer.data.materials[0]; bpy.data.objects.remove(mer); mer=SC.sea(m_,1.,n_,k_); mer.pass_index=4; GX,GY,GR=SC.eau_grille(n_,k_)
loin=[(o,o.location.y) for k in('terre','chateau','arbres') for o in grp[k]]
cycles(W_,W_*9//16,SP); sc.render.film_transparent=True; sc.cycles.max_bounces=2; sc.cycles.diffuse_bounces=1; sc.cycles.glossy_bounces=1; sc.cycles.transparent_max_bounces=8; sc.cycles.sample_clamp_indirect=4; sc.cycles.sample_clamp_direct=8; sc.view_settings.view_transform='Standard'; sc.render.use_persistent_data=True
v=bpy.context.view_layer; v.use_pass_position=v.use_pass_normal=v.use_pass_diffuse_color=v.use_pass_object_index=v.use_pass_material_index=v.use_pass_ambient_occlusion=True
for i,m in enumerate(sorted(bpy.data.materials,key=lambda m:m.name)): m.pass_index=i+1
s_=sc.render.image_settings; s_.media_type='MULTI_LAYER_IMAGE'; s_.file_format='OPEN_EXR_MULTILAYER'; s_.color_depth='32'; os.makedirs(DOS,exist_ok=True)
C0,A_=SC.CAM,SC.AT; vue=(A_-C0).normalized()
for i in range(A0,A1,PAS):
    t0=time.time(); t=i/FPS; ta=int(t*12+1e-6)/12        # les personnages bougent « sur deux », comme en dessin anime
    if os.path.exists(f'{DOS}/{i:04d}.json'): continue
    si=lambda p,ph:math.sin(2*math.pi*t/p+ph)
    pont.matrix_world=Matrix.Translation((0,0,.055*si(4.1,.8)))@rot('X',1.5*si(4.1,0)+.4*si(2.3,1))@rot('Y',1.9*si(5.3,1.2)+.4*si(2.9,.4))
    f=jeu.pose_heros(ta,REP['a']); g=jeu.pose_ami(ta,REP['b'],f); f.apply({k:o for k,o in D['a'].items() if k in REP['a']}); g.apply({k:o for k,o in D['b'].items() if k in REP['b']})
    D['a']['hache'].matrix_local=f.G['hand_d']@SC.AXE
    for k,o in D['b'].items():
        if k.startswith('ecu'): o.matrix_local=g.G['chest']
    w=2*math.pi*ta; d=.045*V_**1.5*(1+np.sin(1.05*w-5*V_+4*U_))+.022*V_**2*(1+np.sin(1.9*w-9*V_+7*U_)); Q=CP+rad*d[:,None]; Q[:,0]+=.05*V_**2*math.sin(.42*w); Q[:,2]+=.05*V_**3*(1+math.sin(.42*w)); pose_co(cape_,(np.c_[Q,np.ones(len(Q))]@np.array(f.G['chest']).T)[:,:3])
    w=2*math.pi*t; d=np.clip((5.95-VP[:,2])/3.1,0,1.1)**.8; Q=VP.copy(); Q[:,1]+=d*(.085*np.sin(.5*w-VP[:,2]*1.1+VP[:,0]*.6)+.040*np.sin(1.15*w-VP[:,2]*2.6+VP[:,0]*1.9)); Q[:,0]+=d*.03*np.sin(.5*w+1); pose_co(voile,Q)
    R=np.array((rot('X',7*si(1.9,.5)-1.5*si(4.1,0))@rot('Y',6*si(2.2,0))).to_3x3()); Q=KP.copy(); Q[lan]=(KP[lan]-PIV)@R.T+PIV; pose_co(coq,Q)
    z,fo=SC.eau_etat(GX,GY,GR,1.,t); pose_co(mer,np.stack([GX,GY,z],-1).reshape(-1,3)); mer.data.attributes['ecume'].data.foreach_set('value',fo.ravel().astype('f'))
    for o,y0 in loin: o.location.y=y0-SC.VIT*t
    e=1-jeu.lisse(-3.5,9.5,t); e=e/(1-jeu.lisse(-3.5,9.5,0)); p=C0-vue*1.9*e+Vector((.0,-.25*e,.30*e+.018*si(4.1,.8)+.012*si(6.3,2))); a=A_+Vector((0,.15*e,.22*e)); CAMO.location=p; CAMO.rotation_euler=(a-p).to_track_quat('-Z','Y').to_euler(); bpy.context.view_layer.update()
    sc.render.filepath=os.path.abspath(f'{DOS}/{i:04d}.exr'); bpy.ops.render.render(write_still=True)
    Mw=CAMO.matrix_world; json.dump({'t':t,'cam':list(Mw.translation),'R':[list(r) for r in Mw.to_3x3()],'lens':CAMO.data.lens,'lan':list(pont.matrix_world@Vector((0,5.18,2.25)))},open(f'{DOS}/{i:04d}.json','w')); print('IMG',i,round(time.time()-t0,1),flush=True)
