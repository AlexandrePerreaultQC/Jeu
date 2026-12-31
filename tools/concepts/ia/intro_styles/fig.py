from util import *
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
SH=.305; J={'pelvis':(0,0,.90),'chest':(0,0,.95),'head':(0,.01,1.47),
 'arm_d':(SH,0,1.375),'fore_d':(SH,0,1.11),'hand_d':(SH-.01,.02,.885),
 'arm_g':(-SH,0,1.375),'fore_g':(-SH,0,1.11),'hand_g':(-SH+.01,.02,.885),
 'thigh_d':(.115,0,.82),'shin_d':(.115,0,.41),'foot_d':(.115,0,.077),
 'thigh_g':(-.115,0,.82),'shin_g':(-.115,0,.41),'foot_g':(-.115,0,.077)}
PAR={'chest':'pelvis','head':'chest'}
for s in 'dg':
    PAR.update({'arm_'+s:'chest','fore_'+s:'arm_'+s,'hand_'+s:'fore_'+s,'thigh_'+s:'pelvis','shin_'+s:'thigh_'+s,'foot_'+s:'shin_'+s})
ORD=['pelvis','chest','head']+[b+s for s in ('_d','_g') for b in ('arm','fore','hand','thigh','shin','foot')]
def weights(name,P,mats=None):
    x,y,z=P.T; n=len(P); W={b:np.zeros(n) for b in ORD}; ax=np.abs(x)
    side='g' if name.endswith('_g') else 'd'
    if name=='canon' or name=='epaule': side='d'
    base=name.replace('_g','').replace('_d','')
    if base in('bras','avant_bras','poing','canon','epaule','bras_fourrure'):
        a=ss(0,1,(ax-.222)/.09+np.maximum(0,1.27-z)/.10)
        if base=='epaule': a=np.full(n,.75)
        f=ss(1.17,1.05,z); h=ss(.91,.86,z)
        if base=='poing': h=ss(.905,.875,z)
        W['chest']=1-a; W['arm_'+side]=a*(1-f); W['fore_'+side]=a*f*(1-h); W['hand_'+side]=a*f*h
    elif base in('cuisse','tibia','pied','botte','tige'):
        a=ss(.88,.76,z); k=ss(.47,.35,z); t=ss(.12,.06,z)
        if base=='pied': t=ss(.13,.09,z)
        W['pelvis']=1-a; W['thigh_'+side]=a*(1-k); W['shin_'+side]=a*k*(1-t); W['foot_'+side]=a*k*t
    elif base in('tete','cheveux','barbe','casque','capuchon','meches'):
        h=ss(1.425,1.525,z)
        if base in('barbe','cheveux'): h=ss(1.38,1.52,z)
        W['head']=h; W['chest']=1-h
    else: # torse, bas, taille, pelerine, sac
        c=ss(.82,1.07,z); 
        l=ss(.86,.60,z)*.85; r=ss(-.09,.09,x)
        W['chest']=c; W['pelvis']=(1-c)*(1-l); W['thigh_d']=(1-c)*l*r; W['thigh_g']=(1-c)*l*(1-r)
        if base=='pelerine':
            a=ss(.20,.36,ax)*.85*c
            for s,m in(('d',x>0),('g',x<0)): W['arm_'+s]=a*m
            W['chest']=W['chest']-a
        nh=ss(1.46,1.54,z)*c*.8 if base=='torse' else 0
        W['head']=W['head']+nh; W['chest']=W['chest']-nh
    return W
def rot(axis,deg): return Matrix.Rotation(math.radians(deg),4,axis)
class Fig:
    """pose : os -> matrice de rotation locale ; bras et jambes par cible (ik)."""
    def __init__(s,root,repos=None): s.root=root; s.loc={}; s.G={}; s.repos=repos if repos is not None else {}
    def fk(s):
        for b in ORD:
            T=Matrix.Translation(J[b]); R=s.loc.get(b,Matrix.Identity(4)); L=T@R@T.inverted()
            if b in s.G and b in getattr(s,'fixed',()): continue
            p=PAR.get(b); s.G[b]=(s.G[p] if p else s.root)@L
    def ik(s,up,lo,end,target,pole,endrot=None):
        """target : monde ; place la jointure `end`."""
        s.fk(); A=s.G[PAR[up]]@Vector(J[up]); T=Vector(target); 
        a=(Vector(J[lo])-Vector(J[up])).length; b=(Vector(J[end])-Vector(J[lo])).length
        d=T-A; D=min(d.length,(a+b)*.999); d.normalize(); D=max(D,abs(a-b)+.01)
        c=(a*a+D*D-b*b)/(2*a*D); h=a*math.sqrt(max(0,1-c*c)); pv=Vector(pole)-A; pv=(pv-d*pv.dot(d)).normalized()
        K=A+d*(a*c)+pv*h; E_=A+d*D
        def fr(p,q,ref,rp,rq,rref):
            def basis(u,r):
                u=u.normalized(); r=(r-u*r.dot(u)).normalized(); return Matrix((r,u,r.cross(u))).transposed()
            R=(basis(q-p,ref)@basis(rq-rp,rref).transposed()).to_4x4(); return Matrix.Translation(p)@R@Matrix.Translation(-rp)
        fwd=Vector((0,-1,0)) if up.startswith('arm') else Vector((0,1,0))
        s.G[up]=fr(A,K,pv,Vector(J[up]),Vector(J[lo]),fwd)
        s.G[lo]=fr(K,E_,pv,Vector(J[lo]),Vector(J[end]),fwd)
        s.fixed=set(getattr(s,'fixed',()))|{up,lo}
        if endrot is not None:
            s.G[end]=Matrix.Translation(E_)@endrot.to_4x4()@Matrix.Translation(-Vector(J[end])); s.fixed.add(end)
        s.fk()
    def apply(s,obs):
        for n,o in obs.items():
            me=o.data
            if n not in s.repos: P=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',P); P=P.reshape(-1,3); s.repos[n]=(P,{b:w for b,w in weights(n,P).items() if np.any(w)})
            P,W=s.repos[n]; Q=np.zeros_like(P); H=np.c_[P,np.ones(len(P))]
            for b,w in W.items():
                if np.any(w): Q+=w[:,None]*(H@np.array(s.G[b]).T)[:,:3]
            me.vertices.foreach_set('co',Q.ravel().astype('f')); me.update()
            if me.has_custom_normals:
                try:
                    with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o]): bpy.ops.mesh.customdata_custom_splitnormals_clear()
                except Exception as e: print(e)
            for p in me.polygons: p.use_smooth=True
