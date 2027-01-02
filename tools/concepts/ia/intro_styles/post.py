import sys,json,numpy as np,OpenEXR,cv2
from sky import *
G=cv2.GaussianBlur
TPS=None; SRC=None; CAMF='r/cam.json'      # animation : instant, image source, camera
def lire(st,w):
    P={}
    for q in OpenEXR.File(SRC or f'r/{st}_{w}.exr').parts:
        for k,c in q.channels.items(): P[k.replace('ViewLayer.','')]=c.pixels
    import os
    if not SRC and os.path.exists(f'r/{st}_{w}_v.exr'):   # voile refaite a part
        for q in OpenEXR.File(f'r/{st}_{w}_v.exr').parts:
            for k,c in q.channels.items():
                k=k.replace('ViewLayer.',''); z=P[k].copy(); H,W=z.shape[:2]; y1,x0,x1=int(.20*H)-3,int(.22*W)+3,int(.42*W)-3; z[:y1,x0:x1]=c.pixels[:y1,x0:x1]; P[k]=z
    R={'rgb':P['Combined'][...,:3].astype('f8'),'a':P['Combined'][...,3].astype('f8'),'pos':np.dstack([P['Position.'+x] for x in 'XYZ']).astype('f8'),'n':np.dstack([P['Normal.'+x] for x in 'XYZ']),'ob':P['Object Index.X'].round().astype(int),'ma':P['Material Index.X'].round().astype(int),'alb':P['Diffuse Color'][...,:3].astype('f8'),'ao':P['Ambient Occlusion'][...,0]}
    return R
def rayons(h,w):
    c=json.load(open(CAMF)); M=np.array(c['R']); x=(np.arange(w)+.5-w/2)/w*36/c['lens']; y=-(np.arange(h)+.5-h/2)/w*36/c['lens']; X,Y=np.meshgrid(x,y); d=np.stack([X,Y,-np.ones_like(X)],-1); d/=np.linalg.norm(d,axis=-1,keepdims=True); return d@M.T,np.array(c['cam']),M,c['lens']
def ecran(v,M,lens,w,h):
    p=np.array(v)@M; return (-p[0]/p[2]*lens/36+.5)*w,(p[1]/p[2]*lens/36)*w+h/2
def brume(c,dist,dr,cam,st,dens,H,col,wisp,ncol,base=.0):
    """voile analytique selon la hauteur, puis nappes de brume qui passent devant et derriere les reliefs."""
    dz=dr[...,2]; t=np.minimum(dist,6000.); k=np.where(abs(dz)<1e-4,1e-4,dz); I=dens*np.exp(-max(cam[2],0)/H)*(1-np.exp(-np.clip(k*t/H,-30,60)))*H/k
    T=np.exp(-np.clip(I,0,50)-base*t)[...,None]; c=c*T+col*(1-T)
    for d,hh,am,sc in wisp:   # du plus loin au plus pres
        p=cam+dr*d; az=np.arctan2(dr[...,1],dr[...,0])*d
        tt=(TPS or 0.)*5/sc; n=fbm2(az/sc+d*.37+tt,p[...,2]/(sc*.32)+d*.11,6,int(d)%97); n2=fbm2(az/(sc*3)+d+tt*.4,p[...,2]*0+d*.7,3,5)
        z=np.maximum(p[...,2],0); a=am*np.exp(-(z/hh)**1.6)*ss(.30,.72,n*.7+n2*.5)*ss(d*.96,d*1.10,dist); a=np.where(p[...,2]<-1.2,0,a)[...,None]; c=c*(1-a)+ncol*a
    return c
def bloom(c,th,am,w,col=(1,1,1)):
    b=np.maximum(c-th,0); o=0
    for s,k in((.003,.5),(.010,.3),(.03,.2),(.08,.12)): o=o+G(b,(0,0),s*w)*k
    return c+o*am*np.array(col)
def dieu(c,mask,xy,am,col,n=60,L=.75):
    """rais de lumiere : le ciel clair, etire depuis le soleil."""
    h,w=mask.shape; s=cv2.resize(mask.astype('f4'),(w//2,h//2)); o=np.zeros_like(s); X,Y=np.meshgrid(np.arange(w//2),np.arange(h//2)); x0,y0=xy[0]/2,xy[1]/2
    for i in range(n):
        k=1-L*i/n; o+=cv2.remap(s,((X-x0)*k+x0).astype('f4'),((Y-y0)*k+y0).astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)*(1-i/n)
    o=G(o,(0,0),w*.0016)/n*2; return c+cv2.resize(o,(w,h))[...,None]*am*np.array(col)
def film(x): x=np.maximum(x,0); return np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1)
def srgb(x): x=np.clip(x,0,1); return np.where(x<.0031308,x*12.92,1.055*x**(1/2.4)-.055)
def sat(c,k): L=(c*[.2126,.7152,.0722]).sum(-1,keepdims=True); return np.maximum(L+(c-L)*k,0)
def vign(c,k,cx=.5,cy=.5):
    h,w=c.shape[:2]; X,Y=np.meshgrid(np.linspace(0,1,w)-cx,np.linspace(0,1,h)-cy); r=np.sqrt(X**2+(Y*.8)**2); return c*(1-k*ss(.28,.80,r))[...,None]
def base(st,w):
    R=lire(st,w); h,w=R['a'].shape; dr,cam,M,lens=rayons(h,w); a=R['a'][...,None]; hit=R['ob']>0; dist=np.where(hit,np.linalg.norm(R['pos']-cam,axis=-1),9e3)
    return R,h,w,dr,cam,M,lens,a,hit,dist
def direct(dr,st): return np.clip((dr*SUN[st]).sum(-1),-1,1)
def st1(w0):
    R,h,w,dr,cam,M,lens,a,hit,dist=base(1,w0); s=sky(dr,1); mu=direct(dr,1); g=np.exp((mu-1)*7)[...,None]
    s=np.minimum(s,14); k=np.where(R['ob']==4,1.5,9)[...,None]; x=R['rgb']; x=x/(1+np.maximum(x-k,0)/k*1.0); x=np.where(x>k,k,x); c=x+s*(1-a); fc=C(.27,.38,.48)*(1-g*.75)+C(.95,.52,.21)*g
    W=[(1500,120,.62,420),(760,42,.60,200),(560,26,.55,150),(330,15,.55,90),(190,8,.5,55),(95,4.0,.38,30),(45,1.9,.28,16)]
    c=brume(c,dist,dr,cam,1,.0012,55,fc,W,fc*1.05+.02,.00010)
    xy=ecran(SUN[1],M,lens,w,h); print('soleil',xy); m=np.minimum(sky(dr,1).mean(-1),3)*(1-R['a'])*np.exp((mu-1)*16)
    c=dieu(c,m,xy,.60,(1.0,.70,.36)); c=bloom(c,1.0,.8,w,(1,.85,.65)); c=film(c*.74); c=sat(c,1.22); c=vign(c,.30); return srgb(c)
def st2(w0):
    R,h,w,dr,cam,M,lens,a,hit,dist=base(2,w0); s=sky(dr,2); mu=direct(dr,2); g=np.exp((mu-1)*12)[...,None]
    c=R['rgb']+s*(1-a); fc=C(.017,.020,.026)*(1-g*.6)+C(.105,.0085,.004)*g
    W=[(1500,130,.7,420),(760,60,.62,220),(560,30,.65,160),(330,16,.60,90),(190,8,.55,55),(95,4.2,.5,30),(45,2.0,.42,16),(20,1.0,.3,9)]
    c=brume(c,dist,dr,cam,2,.0019,70,fc,W,fc*1.25+C(.005,.006,.008),.0004)
    # halo de la lanterne
    lx,ly=ecran(np.array([0,5.23,2.5])-cam,M,lens,w,h); X,Y=np.meshgrid(np.arange(w),np.arange(h)); r=np.hypot(X-lx,Y-ly)/w; c=c+(np.exp(-r/.018)*.55+np.exp(-r/.075)*.10)[...,None]*C(1,.36,.08)
    rng=np.random.default_rng(12); e=np.zeros((h,w,3))   # braises
    for i in range(85):
        q=rng.random(); x,y=(lx+rng.normal(0,.16)*w,ly-rng.gamma(2,.09)*h+rng.normal(.12,.12)*h) if q<.6 else (rng.random()*w,rng.random()*h); z=min(rng.gamma(1.6,.5),1.5); L=z*.0030*w; an=rng.normal(-.9,.5); I=rng.uniform(.6,3)
        cv2.line(e,(int(x*8),int(y*8)),(int((x+L*np.cos(an))*8),int((y+L*np.sin(an))*8)),(1.0*I,.30*I,.05*I),max(1,int(z*w*.0006)),cv2.LINE_AA,3)
    c=c+G(e,(0,0),w*.0006)*1.4+G(e,(0,0),w*.005)*1.6
    c=dieu(c,np.minimum(s.mean(-1),1)*(1-R['a'])*g[...,0],ecran(SUN[2],M,lens,w,h),1.0,(1,.13,.04)); c=bloom(c,.55,.9,w,(1,.6,.4)); c=film(c*1.75); L=c.mean(-1,keepdims=True); c=sat(c,.92); c=c*(1-.10*(1-L))+C(.0,.004,.008)*(1-L); c=np.clip(c,0,1)**1.10
    c=vign(c,.72,.55,.52); gr=np.random.default_rng(1).normal(0,.010,(h,w,1)); return np.clip(srgb(c)+gr,0,1)
if __name__=='__main__':
    st=int(sys.argv[1]); w=int(sys.argv[2]); o={1:'st1',2:'st2',3:'st3',4:'st4'}[st]
    if st>2:
        import post34; f=getattr(post34,o)
    else: f=globals()[o]
    im=f(w); out=int(sys.argv[3]) if len(sys.argv)>3 else w; im=(np.clip(im,0,1)*255+.5).astype('u1')
    if out!=w: im=cv2.resize(im,(out,out*9//16),interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'o/{st}_{out}.png',im[...,::-1])
