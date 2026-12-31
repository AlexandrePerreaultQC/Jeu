from figs import *
import sys,json
exec(open('land.py').read())
K=1.45; SEA=-.38
CAM=Vector((5.0,-1.75,2.3)); AT=Vector((-.25,3.7,2.38)); LENS=29
CY=(-345,860); CTOP=170        # le rocher du chateau
SKYF={}
def hull_d(x,y):
    """distance signee approchee a la flottaison de la coque."""
    t=np.clip((y+4.35)/9.3,0,1); hw=1.72*np.clip(4*t*(1-t),0,1)**.62; dy=np.maximum(np.maximum(-4.35-y,y-4.95),0); return np.hypot(np.maximum(np.abs(x)-hw,0),dy)-np.where((np.abs(x)<hw)&(dy==0),np.minimum(hw-np.abs(x),1),0)
def person_a():
    R=[('laine_tunique',(.09,.15,.23)),('laine_galon',(.45,.36,.18)),('laine_braie',(.12,.11,.10)),('poil',(.05,.035,.025)),('meche',(.05,.035,.025)),('derme',(1,.76,.62)),('cuir',(.75,.62,.5))]
    A=person('m/73-1h.glb','m/74-1_h_longs.glb','m/67-1.glb',('casque','sac'),R)
    root=Matrix.Translation((.42,3.62,.60))@rot('Z',-14)
    f=Fig(root); f.loc['chest']=rot('Z',-10)@rot('X',-6); f.loc['head']=rot('Z',-26)@rot('X',5); f.fk()
    f.ik('thigh_d','shin_d','foot_d',root@Vector((.17,.44,.42)),root@Vector((.35,1.5,.7)),(root.to_3x3()@Matrix.Rotation(.12,3,'X')))
    f.ik('thigh_g','shin_g','foot_g',root@Vector((-.15,-.12,.077)),root@Vector((-.3,1.5,.4)),root.to_3x3())
    hr=(root.to_3x3()@Matrix.Rotation(math.radians(-62),3,'X')@Matrix.Rotation(math.radians(12),3,'Z'))
    f.ik('arm_d','fore_d','hand_d',root@Vector((.40,.20,1.02)),root@Vector((.9,-.6,1.0)),hr)
    f.ik('arm_g','fore_g','hand_g',root@Vector((-.22,.62,1.35)),root@Vector((-.9,-.1,.7)),root.to_3x3()@Matrix.Rotation(math.radians(80),3,'X'))
    f.apply(A)
    ax=load('m/54-1.glb')['hache']; ax.data.transform(f.G['hand_d']@Matrix.Translation((.305,.03,.845))@rot('Y',90)); A['hache']=ax
    return A,f
def person_b(f0):
    R=[('laine_tunique',(.27,.085,.045)),('laine_galon',(.5,.4,.22)),('lin',(.46,.42,.34)),('poil',(.40,.12,.03)),('meche',(.40,.12,.03)),('derme',(1,.78,.66))]
    B=person('m/73-3h.glb','m/74-3_h_longs.glb','m/67-3.glb',('casque',),R)
    root=Matrix.Translation((-.02,2.98,.60))@rot('Z',-22)
    g=Fig(root); g.loc['chest']=rot('Z',-6)@rot('X',-3); g.loc['head']=rot('Z',-34)@rot('X',-3); g.fk()
    sh=f0.G['chest']@Vector((.215,-.13,1.555))
    g.ik('thigh_d','shin_d','foot_d',root@Vector((.15,.10,.077)),root@Vector((.3,1.5,.4)),root.to_3x3()); g.ik('thigh_g','shin_g','foot_g',root@Vector((-.16,-.10,.077)),root@Vector((-.3,1.5,.4)),root.to_3x3()@Matrix.Rotation(.35,3,'Z'))
    g.ik('arm_d','fore_d','hand_d',sh,root@Vector((1.2,-.3,.9)),root.to_3x3()@Matrix.Rotation(math.radians(56),3,'X')@Matrix.Rotation(math.radians(-80),3,'Y'))
    g.ik('arm_g','fore_g','hand_g',root@Vector((-.42,.18,.98)),root@Vector((-.9,-.6,1.0)))
    g.apply(B)
    # bouclier rond au dos
    s=load('m/64-1.glb'); k=list(s.values()); P=np.array([v.co for o in k for v in o.data.vertices]); lo,hi=P.min(0),P.max(0); c=(lo+hi)/2; th=int(np.argmin(hi-lo)); print('BOUCLIER',lo,hi)
    T=g.G['chest']@Matrix.Translation((.0,-.285,1.17))@rot('X',-7)@rot('Z',180)@({1:Matrix.Identity(4),0:rot('Z',90),2:rot('X',90)}[th])@Matrix.Scale(.98,4)@Matrix.Translation(-Vector(c))
    for i,o in enumerate(k): o.data.transform(T); B[f'ecu{i}']=o
    return B,g
def cape(f,A,col):
    """etoffe simulee, epinglee aux epaules, poussee par le vent de la voile."""
    nu,nv=64,60; u=np.linspace(-1,1,nu); v=np.linspace(0,1,nv); U,V=np.meshgrid(u,v,indexing='ij')
    a=U*1.95; rx=.25+.36*V; ry=.18+.46*V
    X=rx*np.sin(a)*(1+.10*np.cos(9*a)*V); Y=-ry*np.cos(a)*(1+.16*np.cos(11*a)*V)-.03-.02*V; Z=1.475-.055*np.abs(np.sin(a))**2-V*1.24
    P=np.stack([X,Y,Z],-1).reshape(-1,3); M=np.array(f.G['chest']); P=(np.c_[P,np.ones(len(P))]@M.T)[:,:3]
    m=mat('cape_laine',col,.95); o=mesh('cape',P,grid(nu,nv),m)
    vg=o.vertex_groups.new(name='pin'); idx=[int(i*nv+j) for i in range(nu) for j in range(3)]; vg.add(idx,1,'REPLACE')
    for q in A.values():
        if q.name.startswith(('hache','cheveux','barbe','poing','tete','pied')): continue
        c=q.modifiers.new('c','COLLISION'); q.collision.thickness_outer=.012
    bpy.ops.object.effector_add(type='WIND'); w=bpy.context.object
    w.field.strength=16; w.field.noise=3; w.rotation_euler=Vector((.75,-.25,.1)).to_track_quat('Z','Y').to_euler()
    cl=o.modifiers.new('cl','CLOTH'); s=cl.settings; s.quality=6; s.mass=.35; s.vertex_group_mass='pin'; s.tension_stiffness=20; s.bending_stiffness=.6; s.air_damping=1.2; cl.collision_settings.distance_min=.012; cl.collision_settings.use_self_collision=False
    sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=46; cl.point_cache.frame_end=46
    for fr in range(1,47): sc.frame_set(fr)
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me
    # jamais sous l'armure : rayon du corps par angle et par hauteur, la cape passe au large, avec des plis
    from scipy.ndimage import maximum_filter,gaussian_filter
    Mi=np.array(f.root.inverted()); B=np.concatenate([np.array([v.co for v in q.data.vertices]) for k,q in A.items() if k in('torse','torse_a','taille','bas')]); B=(np.c_[B,np.ones(len(B))]@Mi.T)[:,:3]
    na,nz=48,60; R_=np.zeros((na,nz)); ia=((np.arctan2(B[:,0],-B[:,1])/(2*np.pi)+.5)*na).astype(int)%na; iz=np.clip(((B[:,2]-.3)/1.3*nz).astype(int),0,nz-1); np.maximum.at(R_,(ia,iz),np.hypot(B[:,0],B[:,1])); R_=gaussian_filter(maximum_filter(R_,(5,5),mode=('wrap','nearest')),1.2,mode=('wrap','nearest'))
    Q=np.array([v.co for v in me.vertices]); Q=(np.c_[Q,np.ones(len(Q))]@Mi.T)[:,:3]; an=np.arctan2(Q[:,0],-Q[:,1]); r=np.hypot(Q[:,0],Q[:,1]); vv=np.tile(v,nu); aa=np.repeat(u,nv)*1.95
    need=R_[((an/(2*np.pi)+.5)*na).astype(int)%na,np.clip(((Q[:,2]-.3)/1.3*nz).astype(int),0,nz-1)]+.022
    pl=(.030*vv**.7)*(1+np.cos(aa*8.5+1.2*np.sin(vv*3)))+.018*vv*(1+np.cos(aa*17+2)); r2=np.maximum(r,need*ss(.02,.12,vv))+pl+.10*vv**2
    k=(r2/np.maximum(r,.05))[:,None]; Q[:,:2]=Q[:,:2]*k; Q[:,0]-=.13*vv**2.2; Q[:,1]-=.05*vv**2; Mr=np.array(f.root); Q=(np.c_[Q,np.ones(len(Q))]@Mr.T)[:,:3]
    G_=Q.reshape(nu,nv,3); G2=gaussian_filter(G_,(1.0,1.0,0),mode='nearest'); G2[:,:2]=G_[:,:2]; me.vertices.foreach_set('co',G2.reshape(-1,3).astype('f').ravel()); me.update()
    for q in A.values(): q.modifiers.clear()
    bpy.data.objects.remove(w)
    so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.014; su=o.modifiers.new('ss','SUBSURF'); su.levels=su.render_levels=1
    return o
def build():
    reset(); sc=bpy.context.scene; S={}
    s=load('m/129-1.glb')
    for o in s.values():
        o.data.transform(Matrix.Scale(K,4))
        if 'voile' in o.name: o.data.transform(Matrix.Translation((0,0,6.03))@Matrix.Diagonal((1,1,.80,1))@Matrix.Translation((0,0,-6.03)))
        ids={i for i,m in enumerate(o.data.materials) if m.name.startswith('signe1')}
        if ids:   # emblème : l'anneau tressé au lieu du corbeau
            uv=o.data.uv_layers.active.data
            for p in o.data.polygons:
                if p.material_index in ids:
                    for l in p.loop_indices: a,b=uv[l].uv; uv[l].uv=(a%.5+.5,b%.5)
    import bmesh   # l'écoute qui passait devant les deux amis
    for o in s.values():
        bm=bmesh.new(); bm.from_mesh(o.data); kc={i for i,m in enumerate(o.data.materials) if m.name.startswith('corde')}
        D=[q for q in bm.faces if q.material_index in kc and 1.36<abs(q.calc_center_median().x)<2.1 and -1.95<q.calc_center_median().y<.95 and 1.0<q.calc_center_median().z<2.2 and (q.calc_center_median().y>-1.05 or abs(q.calc_center_median().x)>1.45)]
        bmesh.ops.delete(bm,geom=D,context='FACES'); bm.to_mesh(o.data); bm.free()
    import cv2   # emblème net : deux brins tressés, un pour chaque ami
    im=next(i for i in bpy.data.images if i.name.startswith('signe1')); W,H=im.size; q=W//2; k=4; N=q*k; art=np.zeros((N,N),'u1'); t=np.linspace(0,2*np.pi,1601)
    def brin(sg,a,b,ep,val,rr=.33,am=.085,n=6):
        m=(t>=a)&(t<=b); r=rr+sg*am*np.sin(n*t[m]); P=np.stack([.5+r*np.cos(t[m]),.5+r*np.sin(t[m])],-1)*N; cv2.polylines(art,[P.astype(int)],False,val,int(ep*N),cv2.LINE_AA)
    for rr,am,n,e in((.262,.056,6,.034),(.105,.044,3,.026)):
        for sg in(1,-1): brin(sg,0,7,e,255,rr,am,n)
        for j in range(2*n):   # dessus, dessous, en alternance
            c=j*np.pi/n; sg=1 if j%2 else -1; d=.095*6/n
            for a,b in((c-d,c+d),(c-d+2*np.pi,c+d+2*np.pi)): brin(sg,a,b,e*1.9,0,rr,am,n)
            g=d+1.6*e/rr
            for a,b in((c-g,c+g),(c-g+2*np.pi,c+g+2*np.pi)): brin(sg,a,b,e,255,rr,am,n)
    cv2.imwrite('o/art.png',cv2.resize(art,(600,600),interpolation=cv2.INTER_AREA))
    art=cv2.resize(art,(q,H//2 if H<W else q),interpolation=cv2.INTER_AREA)/255.; px=np.empty(W*H*4,'f'); im.pixels.foreach_get(px); px=px.reshape(H,W,4); hh=art.shape[0]; px[:hh,q:q+q]=np.dstack([np.full(art.shape,.82),np.full(art.shape,.78),np.full(art.shape,.68),art[::-1]]); im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    S['bateau']=list(s.values())
    ch=[m for m in s['barque_coque'].data.materials if m.name.startswith('chene')][0]; L=[]
    for i in range(9):   # plancher de proue, planche par planche
        y=2.02+i*.235; hw=1.30*max(.1,1-((y-1.0)/3.5)**2)**.6; bpy.ops.mesh.primitive_cube_add(size=1,location=(0,y,.565)); b=bpy.context.object; b.scale=(2*hw,.225,.05); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        uv=b.data.uv_layers.active.data
        for l in uv: l.uv=(l.uv[0]*.12+i*.13,l.uv[1]*1.6)
        b.data.materials.append(ch); L.append(b); q=b.data.color_attributes.new('Color','FLOAT_COLOR','CORNER'); q.data.foreach_set('color',[.62+.07*(i%3)]*len(q.data)*4)
    S['bateau']+=L
    A,f=person_a(); B,g=person_b(f); c=cape(f,A,(.055,.058,.070)); S['heros']=list(A.values())+[c]; S['ami']=list(B.values())
    return S,f,g
def surroundings(S,trees=True,castle=True,amp=1.,far=1.):
    rk=mat('roc',(.12,.118,.115),.95); nt=rk.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
    at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='teinte'; nt.links.new(at.outputs['Color'],b.inputs['Base Color'])
    n=mat('eau',(.02,.05,.06),.07); S['eau']=[sea(n,amp)]
    fo=nw=n.node_tree; bs=[q for q in fo.nodes if q.type=='BSDF_PRINCIPLED'][0]; bs.inputs['IOR'].default_value=1.33
    a=fo.nodes.new('ShaderNodeAttribute'); a.attribute_name='ecume'; mx=fo.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; fo.links.new(a.outputs['Fac'],mx.inputs[0]); mx.inputs[6].default_value=(.018,.045,.055,1); mx.inputs[7].default_value=(.75,.8,.8,1); fo.links.new(mx.outputs[2],bs.inputs['Base Color'])
    mr=fo.nodes.new('ShaderNodeMapRange'); fo.links.new(a.outputs['Fac'],mr.inputs[0]); mr.inputs[3].default_value=.07; mr.inputs[4].default_value=.8; fo.links.new(mr.outputs[0],bs.inputs['Roughness'])
    S['terre']=[]
    cx,cy=CY
    S['terre'].append(land('crag',cx,cy,380,380,crag(cx,cy,CTOP,300,112,1),rk,620))
    for i,(x,y,t,r) in enumerate([(6,150,15,17),(30,205,24,24),(-160,95,20,17),(-470,520,46,60),(-20,640,30,60)]): S['terre'].append(land(f'ecueil{i}',x,y,r*1.5,r*1.5,crag(x,y,t,r,r*.12,i+3),rk,220))
    S['terre'].append(land('m1',-1900,2000,1500,1300,ridge_(-1900,2000,1500,1300,760,3),rk,420)); S['terre'].append(land('m2',150,2900,1500,900,ridge_(150,2900,1500,900,520,11),rk,420))
    for o in S['terre']:
        me=o.data; nn=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('normal',nn); nn=nn.reshape(-1,3); co=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
        big=o.name.startswith('m'); v=fbm2(co[:,0]/(60 if big else 9),co[:,1]/(60 if big else 9)+co[:,2]/7,5,2)[:,None]
        roc=np.array([.13,.125,.125])*(.45+1.1*v); her=np.array([.075,.095,.035])*(.5+v); nei=np.array([.7,.74,.8])
        w=ss(.62,.85,nn[:,2]+.25*(v[:,0]-.5))[:,None]; c=roc*(1-w)+her*w
        if big: w=(ss(170,330,co[:,2]+200*(v[:,0]-.5))*ss(.35,.7,nn[:,2]))[:,None]; c=c*(1-w)+nei*w
        w=ss(3.0,.4,co[:,2])[:,None]; c=c*(1-.7*w)
        at=me.color_attributes.new('teinte','FLOAT_COLOR','POINT'); at.data.foreach_set('color',np.c_[c,np.ones(len(c))].astype('f').ravel())
    if castle:
        c=load('m/109-1.glb'); d=math.degrees(math.atan2(CAM.y-cy,CAM.x-cx))+90-32
        T=Matrix.Translation((cx,cy,CTOP-4))@rot('Z',d)@Matrix.Scale(2.15,4)@Matrix.Translation((0,-12,0)); S['chateau']=[]
        for k,o in c.items():
            if k=='sol': bpy.data.objects.remove(o); continue
            o.data.transform(T); S['chateau'].append(o)
            for m in o.data.materials:   # bannières unies, sans signe ; vitraux allumés
                q=[z for z in m.node_tree.nodes if z.type=='BSDF_PRINCIPLED'][0]
                if m.name.startswith('signe1'):
                    for l in list(q.inputs['Base Color'].links)+list(q.inputs['Alpha'].links): m.node_tree.links.remove(l)
                    q.inputs['Base Color'].default_value=(.25,.02,.02,1); q.inputs['Alpha'].default_value=0
    if trees:
        t=load('m/121-1.glb'); os_=list(t.values()); print('SAPIN',[(o.name,len(o.data.polygons),[round(x,1) for x in o.dimensions]) for o in os_])
        bpy.ops.object.select_all(action='DESELECT')
        for o in os_: o.select_set(True)
        bpy.context.view_layer.objects.active=os_[0]
        if len(os_)>1: bpy.ops.object.join()
        T0=bpy.context.view_layer.objects.active; S['arbres']=[T0]; r=np.random.default_rng(4); h0=T0.dimensions.z
        dg=bpy.context.evaluated_depsgraph_get(); n=0
        for _ in range(9000):
            if n>620: break
            k=r.integers(0,10); 
            if k<7: q=r.uniform(110,310); a=r.uniform(0,6.28); x,y=cx+q*math.cos(a),cy+q*math.sin(a)
            else: x,y,rr=[(30,205,18),(-470,520,50),(-20,640,46)][k-7]; x+=r.uniform(-rr,rr); y+=r.uniform(-rr,rr)
            h=sc_ray(dg,x,y)
            if h is None or h[1].z<2.5 or h[2].z<.55 or not h[3].startswith(('crag','ecueil')): continue
            o=T0.copy(); bpy.context.scene.collection.objects.link(o); s=r.uniform(7,15)/h0; o.matrix_world=Matrix.Translation(h[1]-Vector((0,0,.4)))@rot('Z',r.uniform(0,360))@Matrix.Diagonal((s*.9,s*.9,s*r.uniform(.9,1.3),1)); S['arbres'].append(o); n+=1
        T0.location=(0,0,-500); print('ARBRES',n)
def sc_ray(dg,x,y):
    h=bpy.context.scene.ray_cast(dg,(x,y,300),(0,0,-1)); return (h[0],h[1],h[2],h[4].name) if h[0] else None
