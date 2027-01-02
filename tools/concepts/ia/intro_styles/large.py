# python large.py <largeur> <echantillons> <dossier> <cadrage...> : deuxieme image de chargement, le grand navire et la flotte au couchant, vus de haut et de l'arriere
import sys,json,time
W_,SP,DOS,VUES=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],sys.argv[4:]
sys.argv=['style.py','3',str(W_),str(SP)]; src=open('style.py').read(); exec(src.split("E_=envmap(st)")[0])
from scene import *
import scene as SC, sky5
VUE={ # oeil, cap de la visee (degres a gauche du nord), hauteur de visee, focale, navire (x, y, cap de plus)
 'a':((0,-88,13),10.5,2.2,34,(2,-12,4)),
 'b':((0,-88,19),13,1.2,34,(4,-10,-8)),
 'c':((20,-80,9),15,3.0,32,(8,-16,12)),
 'd':((22,-84,9.5),12.5,1.1,32,(13,-22,27)),
 'e':((14,-86,8),12,2.9,33,(-8,-22,-34))}
FLOTTE=[(-58,62,34),(74,150,-4),(-166,165,50),(44,300,6),(-28,215,4),(-205,300,0)]      # les autres navires : x, y, ecart de cap
eau((.02,.05,.10),.10)
for o in grp['bateau']: bpy.data.objects.remove(o)
flat_normals(); m_=grp['eau'][0].data.materials[0]; bpy.data.objects.remove(grp['eau'][0]); grp['bateau']=grp['eau']=[]
for o in grp['terre']+grp['arbres']:
    p=o.matrix_world.translation
    if o.name.startswith(('ecueil0','ecueil1','ecueil2')) or (o in grp['arbres'] and abs(p.x+30)<400 and p.y<260): o.hide_render=True
import bmesh
nav=load('m/130-2.glb')
def sans_cygne(o):
    """comme dans le jeu : ni cygne ni lanternes ; la volute de poupe se repete a la proue."""
    nm=[m.name.split('.')[0] for m in o.data.materials]; bm=bmesh.new(); bm.from_mesh(o.data); X=[]; V=[]
    for f in bm.faces:
        n=nm[f.material_index]; c=f.calc_center_median()
        if n in('lisse','lueur') or (n=='dorure' and c.y>6 and c.z>4.3) or (n=='laiton' and ((c.y>13.3 and c.z>5) or (c.y<-11.3 and c.z>7.9))): X.append(f)
        elif c.y<-11.15 and c.z>3.9 and abs(c.x)<.5 and n in('chene','dorure','rouge'): V.append(f)
    d=bmesh.ops.duplicate(bm,geom=V)['geom']; vs=[g for g in d if isinstance(g,bmesh.types.BMVert)]; fs=[g for g in d if isinstance(g,bmesh.types.BMFace)]
    for v in vs: v.co.y=1.2-v.co.y
    bmesh.ops.reverse_faces(bm,faces=fs); bmesh.ops.delete(bm,geom=X,context='FACES'); bm.to_mesh(o.data); bm.free()
sans_cygne(nav['navire_coque']); import blasons; TB,ECU=blasons.lire(); blasons.effacer(nav['navire_voile']); blasons.effacer(nav['navire_flamme'],None)
BLASONS=['soleil','sapin','losange','chevrons','lune','trident','tour']      # un par navire : le grand, puis FLOTTE ; pas la croix (signe religieux)
ecus=[blasons.poser(nav['navire_voile'],k,TB,ECU) for k in BLASONS]; nav=list(nav.values())
for o in nav: o.pass_index=1
eq=grp['heros']; pied=Vector((.05,4.0,.60))
def cap(x,y,e): return rot('Z',math.degrees(math.atan2(CY[1]-y,CY[0]-x))-90+e)
E_=sky5.envmap(); im=bpy.data.images.new('ciel',E_.shape[1],E_.shape[0],float_buffer=True); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(np.dstack([E_,np.ones(E_.shape[:2])]).astype('f').ravel())
W=bpy.data.worlds.new('w'); sc.world=W; W.use_nodes=True; nt=W.node_tree; bg=nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground'); te=nt.nodes.new('ShaderNodeTexEnvironment'); te.image=im; nt.links.new(te.outputs[0],bg.inputs[0])
sun(Vector(sky5.SOLEIL).to_track_quat('Z','Y').to_euler(),3.4,.01,(1,.9,.8)); glow(('vitrail',),2.,('chateau',))
def hull2(x,y):
    t=np.clip((y+12.5)/26.,0,1); hw=4.1*np.clip(4*t*(1-t),0,1)**.6; dy=np.maximum(np.maximum(-12.5-y,y-13.5),0); return np.hypot(np.maximum(np.abs(x)-hw,0),dy)-np.where((np.abs(x)<hw)&(dy==0),np.minimum(hw-np.abs(x),3),0)
def mer(M,n,q):
    c=SC.CAM; fw=math.atan2(SC.AT.y-c.y,SC.AT.x-c.x); R=np.geomspace(14,9000,n); A=fw+np.linspace(-.78,.78,q); r,a=np.meshgrid(R,A,indexing='ij'); x,y=c.x+r*np.cos(a),c.y+r*np.sin(a)
    z=SC.waves(x,y,1.5,3,0.); cr=ss(.24,.62,z)*(r<330); n1=SC.fbm2(x*1.1,y*1.1,5,3); n2=SC.fbm2(x*.35,y*.35,4,8); n3=SC.fbm2(x*3,y*3,4,12); f=cr*ss(.50,.66,n1)*.8*ss(.42,.6,n2)*ss(330,150,r)
    for m in M:
        I=np.array(m.inverted()); X=I[0,0]*x+I[0,1]*y+I[0,3]; Y=I[1,0]*x+I[1,1]*y+I[1,3]; d=hull2(X,Y); z=np.where(d<14,z*(.45+.55*ss(.2,14,d)),z); kk=ss(-.5,-1.6,d); z=z*(1-kk)-.5*kk
        g=ss(1.0,.05,d+(n1-.5)*2.6)*(.45+.55*ss(-8,9,Y))*(.35+.65*ss(.36,.56,n3)); wk=np.exp(-((np.abs(X)-(3.0+(10-Y)*.20))/(.45+.05*np.maximum(10-Y,0)))**2)*(Y<10)*(d>.2)*np.exp(-np.maximum(10-Y,0)/34); g=np.maximum(g,wk*ss(.42,.6,n1)*1.1)
        b=np.exp(-(X/(1.6+.05*np.maximum(-12-Y,0)))**2)*(Y<-11.5)*np.exp(-np.maximum(-12-Y,0)/40)*ss(.40,.58,n1*.6+n3*.4); f=np.maximum(f,np.maximum(g,b))
    f=np.clip(f,0,1); o=mesh('mer',np.stack([x,y,z],-1).reshape(-1,3),grid(n,q)[:,::-1],m_); at=o.data.attributes.new('ecume','FLOAT','POINT'); at.data.foreach_set('value',f.ravel().astype('f')); o.pass_index=4; return o
cycles(W_,W_*9//16,SP); sc.render.film_transparent=True; sc.cycles.max_bounces=3; sc.cycles.transparent_max_bounces=8; sc.cycles.sample_clamp_indirect=4; sc.cycles.sample_clamp_direct=8; sc.view_settings.view_transform='Standard'
v=bpy.context.view_layer; v.use_pass_position=v.use_pass_normal=v.use_pass_diffuse_color=v.use_pass_object_index=v.use_pass_material_index=v.use_pass_ambient_occlusion=True
Ms=sorted(bpy.data.materials,key=lambda m:m.name)
for i,m in enumerate(Ms): m.pass_index=i+1
noms=lambda *p:[m.pass_index for m in Ms if m.name.startswith(p)]
voile=noms('toile','blason'); voile+=[m.pass_index for o in nav if 'voile' in o.name for m in o.data.materials if m and m.name.startswith(('laine','toile'))]; vit=noms('vitrail')
s_=sc.render.image_settings; s_.media_type='MULTI_LAYER_IMAGE'; s_.file_format='OPEN_EXR_MULTILAYER'; s_.color_depth='32'; os.makedirs(DOS,exist_ok=True); tmp=[]
def copie(o,M): q=o.copy(); sc.collection.objects.link(q); q.parent=None; q.matrix_world=M; tmp.append(q); return q
for o in eq+grp['ami']+nav+ecus: o.hide_render=True
for k in VUES:
    t0=time.time(); p,b,h,l,(sx,sy,sc_)=VUE[k]; p=Vector(p); b=math.radians(b); a=p+Vector((-math.sin(b)*60,math.cos(b)*60,h)); SC.CAM,SC.AT=p,a
    for o in tmp: bpy.data.objects.remove(o)
    tmp.clear(); M=[Matrix.Translation((sx,sy,0))@cap(sx,sy,sc_)]+[Matrix.Translation((x,y,0))@cap(x,y,e) for x,y,e in FLOTTE]
    for i,m in enumerate(M):
        m2=m@rot('Y',-2.5+1.7*math.sin(i*2.1))@rot('X',1.5*math.sin(i*1.3))
        for o in nav+[ecus[i%len(ecus)]]: copie(o,m2).hide_render=False
        if i<1:
            for X,Y,Z,r in((-.9,10.2,1.75,4),(.55,10.6,1.75,-10),(1.9,8.4,1.72,-25),(-2.3,7.6,1.72,20),(0,-8.75,3.47,0)):
                for o in eq: q=copie(o,m2@Matrix.Translation((X,Y,Z))@rot('Z',r)@Matrix.Translation(-pied)@o.matrix_world); q.hide_render=False
    n,q_=(1500,1800) if W_>1300 else (700,900); tmp.append(mer(M,n,q_)); CAMO.location=p; CAMO.data.lens=l; CAMO.rotation_euler=(a-p).to_track_quat('-Z','Y').to_euler(); bpy.context.view_layer.update()
    sc.render.filepath=os.path.abspath(f'{DOS}/{k}.exr'); bpy.ops.render.render(write_still=True); Mw=CAMO.matrix_world
    json.dump({'t':5.,'cam':list(Mw.translation),'R':[list(r) for r in Mw.to_3x3()],'lens':CAMO.data.lens,'voile':voile,'vitrail':vit},open(f'{DOS}/{k}.json','w')); print('IMG',k,round(time.time()-t0,1),flush=True)
