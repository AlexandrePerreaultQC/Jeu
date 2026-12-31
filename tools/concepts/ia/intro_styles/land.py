def fbm2(x,y,oct=6,seed=0,ridge=False,gain=.5):
    out=np.zeros_like(x,dtype=float); a=1.; t=0
    for o in range(oct):
        f=2**o; X=x*f+17.3*o+seed*3.1; Y=y*f-9.7*o+seed*7.7; i=np.floor(X); j=np.floor(Y); u=X-i; v=Y-j; u=u*u*u*(u*(u*6-15)+10); v=v*v*v*(v*(v*6-15)+10)
        def h(p,q):
            s=np.sin(p*127.1+q*311.7+seed*74.7+o*13.1)*43758.5453; return s-np.floor(s)
        n=(h(i,j)*(1-u)+h(i+1,j)*u)*(1-v)+(h(i,j+1)*(1-u)+h(i+1,j+1)*u)*v
        if ridge: n=(1-abs(2*n-1))**2
        out+=a*n; t+=a; a*=gain
    return out/t
def mesh(name,V,F,mat=None,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],F.tolist()); me.update()
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
def grid(nu,nv):
    I=np.arange(nu*nv).reshape(nu,nv); return np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4)
def mat(name,col=(.5,.5,.5),rough=.8,metal=0,emit=None,es=1):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=es
    return m
VIT=2.2   # vitesse du drakkar (m/s) : l'eau recule d'autant
def waves(x,y,amp=1.,seed=3,t=0.):
    y=y+VIT*t
    r=np.random.default_rng(seed); z=np.zeros_like(x); d=np.hypot(x-CAM.x,y-VIT*t-CAM.y)
    for k in range(80):
        L=24*(.91**k); th=1.95+r.normal(0,.6); kx,ky=np.cos(th)*2*np.pi/L,np.sin(th)*2*np.pi/L; a=.0105*L**.93*amp*r.uniform(.6,1.3)
        p=np.sin(kx*x+ky*y+r.uniform(0,6.28)-t*math.sqrt(9.81*2*np.pi/L)*.8); z+=a*(1.6*((p+1)/2)**1.7-.65)*np.clip(1.7-d/(L*75),0,1)
    return z
def eau_grille(n=1000,k=1200):
    fw=math.atan2(AT.y-CAM.y,AT.x-CAM.x); ox,oy=CAM.x-1.6*math.cos(fw),CAM.y-1.6*math.sin(fw); R=np.geomspace(2.6,9000,n); A=fw+np.linspace(-1.12,1.12,k); r,a=np.meshgrid(R,A,indexing='ij'); return ox+r*np.cos(a),oy+r*np.sin(a),r
def eau_etat(x,y,r,amp=1.,t=0.):
    """hauteur et ecume de la mer a l'instant t."""
    Y=y+VIT*t; z=waves(x,y,amp,3,t); d=hull_d(x,y); calm=.35+.65*ss(.2,5,d); cr=ss(.16*amp,.42*amp,z)*(r<70); z=z*calm; z+.10*np.exp(-np.maximum(d,0)/.5)*ss(0,4.5,y); kk=ss(-.35,-.8,d); z=z*(1-kk)-.12*kk
    n1=np.zeros_like(x)+.5; n2=n1.copy(); n3=n1.copy(); m=r<75; n1[m]=fbm2(x[m]*2.6,Y[m]*2.6+.25*t,5,3); n2[m]=fbm2(x[m]*.9,Y[m]*.9,4,8); n3[m]=fbm2(x[m]*7,Y[m]*7,4,12)
    f=ss(.34,.02,d+(n1-.5)*1.1)*(.5+.5*ss(-3,4,y))*(.35+.65*ss(.36,.56,n3))
    wk=np.exp(-((np.abs(x)-(1.2+(4.6-y)*.33))/(.16+.05*np.maximum(4.6-y,0)))**2)*(y<4.6)*(d>.1)*np.exp(-np.maximum(4.6-y,0)/9); f=np.maximum(f,wk*ss(.42,.62,n1)*1.1)
    f=np.maximum(f,cr*ss(.50,.66,n1)*.8*ss(.4,.6,n2)); f=np.clip(f,0,1); return z+.03*f+SEA,f
def sea(m,amp=1.,n=1000,k=1200,t=0.):
    x,y,r=eau_grille(n,k); z,f=eau_etat(x,y,r,amp,t); o=mesh('mer',np.stack([x,y,z],-1).reshape(-1,3),grid(n,k)[:,::-1],m); at=o.data.attributes.new('ecume','FLOAT','POINT'); at.data.foreach_set('value',f.ravel().astype('f')); return o
def land(name,cx,cy,w,d,fn,m,n=420):
    u=np.linspace(-1,1,n); x,y=np.meshgrid(cx+u*w,cy+u*d,indexing='ij'); z=fn(x,y)
    return mesh(name,np.stack([x,y,z],-1).reshape(-1,3),grid(n,n),m)
def crag(cx,cy,top,rad,flat,seed=1):
    s=rad/170
    def f(x,y):
        n=fbm2(x/(90*s),y/(90*s),6,seed); q=np.hypot(x-cx,(y-cy))/rad*(.72+.56*n); r=fbm2(x/(38*s),y/(38*s),5,seed+5,True)
        fl=flat/rad; z=top*(1-ss(fl,1.05,q)**.62)+(r-.45)*top*.5*ss(fl*.9,fl*1.7,q)
        st=16*s; z2=np.floor(z/st)*st+st*ss(.55,1,(z/st)%1); z=np.where(q<fl,top,z*.82+z2*.18); return np.where(q>1.12,-12,z)-1.5
    return f
def ridge_(cx,cy,w,d,h,seed):
    def f(x,y):
        q=np.hypot((x-cx)/w,(y-cy)/d); r=fbm2(x/620,y/620,8,seed,True,.48); return h*(r**1.25)*1.75*ss(1,.25,q)-10
    return f
