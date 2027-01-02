import post,math
from post import *
from numba import njit
GOELANDS=[(.52,.20,1.5),(.565,.15,1.1),(.60,.235,.8),(.49,.30,.7),(.655,.12,.9),(.47,.36,.5)]   # x, y, taille
def lum(c): return (c*[.2126,.7152,.0722]).sum(-1)
def regions(alb,key,dist):
    """couleur moyenne de chaque matiere : l'aplat du dessin anime."""
    k,inv=np.unique(key.ravel(),return_inverse=True); n=np.bincount(inv); o=np.stack([np.bincount(inv,alb[...,i].ravel())/n for i in range(3)],-1); return o[inv].reshape(alb.shape)
def kuwa(c,r):
    """filtre de Kuwahara a huit secteurs adoucis : aplats de peinture, bords nets."""
    c=c.astype('f4'); num=0; den=0; X,Y=np.meshgrid(np.arange(-r,r+1),np.arange(-r,r+1)); a=np.arctan2(Y,X); g=np.exp(-(X**2+Y**2)/(2*(r*.5)**2))
    for k in range(8):
        d=np.angle(np.exp(1j*(a-k*np.pi/4))); K=(g*np.exp(-(d/.42)**2)).astype('f4'); K[r,r]=g[r,r]; K/=K.sum(); m=cv2.filter2D(c,-1,K,borderType=cv2.BORDER_REFLECT); v=np.maximum(cv2.filter2D(c*c,-1,K,borderType=cv2.BORDER_REFLECT)-m*m,0).sum(-1); q=(1/(1e-4+np.sqrt(v)))[...,None]**8; q=q/1e6; num=num+m*q; den=den+q
    return num/den
def ciel_anime(dr,h,w):
    s=sky(dr,3); d=dr.copy(); z=np.maximum(d[...,2],0); az=np.arctan2(d[...,1],d[...,0])*180/np.pi; el=np.arcsin(np.clip(d[...,2],-1,1))*180/np.pi
    for k,(b,hh,sc,t,op) in enumerate([(9,10,15,(.90,.92,.92),.8),(4,8,9,(.96,.95,.92),.95),(1.0,5,6,(.88,.92,.94),.9)]):   # trois rangs de cumulus peints
        X=az/sc+k*13.7; big=fbm2(X*.8,0*X+k,3,40+k); tp=b+hh*(big*1.8-.35); n=fbm2(X*2.6,el/sc*3.4+k,6,50+k); f=(tp-el)/hh+(n-.5)*1.1; m=ss(.0,.05,f)*ss(b-hh*.9-3,b-hh*.1,el+n*3)
        n2=fbm2(X*2.6+.10,el/sc*3.4+k+.16,6,50+k); lit=ss(-.015,.03,(n-n2)+.10*(.5-f)); sh=np.array([.60,.70,.78]); col=np.array(t)*lit[...,None]+(sh*(1-.0*k))*(1-lit[...,None]); s=s*(1-(m*op)[...,None])+col*(m*op)[...,None]
    return kuwa(s,max(3,w//320))
def st3(w0):
    R,h,w,dr,cam,M,lens,a,hit,dist=base(3,w0); u=w/1920; ob,ma=R['ob'],R['ma']; alb=np.clip(R['alb'],.004,1); rgb=R['rgb']; near=(ob>=1)&(ob<=3); eau_=ob==4; loin=ob>=5
    key=ob*1000+ma; f=regions(alb,key,dist); a0=cv2.bilateralFilter(alb.astype('f4'),0,.06,6*u+1).astype('f8'); al=a0*.38+f*.62
    met=lum(alb)<.02; al=np.where(met[...,None],np.maximum(al,cv2.bilateralFilter(rgb.astype('f4'),0,.1,5*u+1)*.7),al)
    L=lum(rgb)/np.maximum(lum(alb),.02); L=np.where(met,lum(rgb)*3.2,L); L=cv2.bilateralFilter(np.clip(L,0,4).astype('f4'),0,.5,3.2*u+.8).astype('f8')
    lit=ss(.62,.72,L)[...,None]; deep=(1-ss(.17,.23,L))[...,None]; hi=ss(1.75,1.9,L)[...,None]
    al=np.clip(al,0,1)**.86; sh=np.where(((ob==2)|(ob==3))[...,None],C(.55,.50,.55),C(.42,.47,.58)); c=al*(lit*C(1.12,1.08,1.0)+(1-lit)*sh)*(1-.42*deep)+hi*al*.22; c=sat(c,1.10)*1.18
    # lointain : lavis
    t=np.where(loin[...,None],np.clip(al,.02,1)*(ss(.5,.8,L)[...,None]*C(1.25,1.2,1.1)+(1-ss(.5,.8,L)[...,None])*C(.46,.56,.70)),0); t=kuwa(t,max(3,int(5*u))); c=np.where(loin[...,None],t,c)
    # mer : aplats, crêtes et traits
    e=lum(rgb); e=G(e,(0,0),1.6*u); m=G(e,(0,0),90*u); q=e/(m+1e-6); T1=ss(.80,.86,q)[...,None]; T2=ss(1.12,1.18,q)[...,None]; T3=ss(1.55,1.65,q)[...,None]; D=ss(5,160,dist)[...,None]
    s=C(.030,.105,.155)*(1-T1)+C(.065,.185,.245)*T1; s=s*(1-T2)+C(.17,.34,.40)*T2; s=s*(1-T3)+C(.62,.76,.78)*T3; s=s*(1-D*.55)+C(.24,.40,.46)*D*.55
    fo=ss(.30,.36,G(alb[...,2]-alb[...,0]*.2,(0,0),1.0*u)); s=s*(1-fo[...,None])+C(.88,.93,.92)*fo[...,None]; c=np.where(eau_[...,None],s,c)
    c=np.where(hit[...,None],c,0); sk=ciel_anime(dr,h,w); c=np.where(hit[...,None],c,sk)
    # traits a l'encre
    def saut(x,k): 
        o=0
        for dx,dy in((1,0),(0,1),(1,1),(1,-1)): o=np.maximum(o,abs(x-np.roll(x,(dy,dx),(0,1))))
        return o
    ld=np.log(dist); E=np.maximum(ss(.05,.10,saut(ld,1)),0); N=R['n']; ne=np.zeros((h,w))
    for i in range(3): ne=np.maximum(ne,saut(G(N[...,i],(0,0),.7*u+.01),1))
    En=ss(.50,.85,ne)*.8; Em=(saut(ma.astype(float),1)>0)*.62; Eo=(saut(ob.astype(float),1)>0)*1.
    ink=np.where(near|np.roll(near,1,0)|np.roll(near,1,1),np.maximum.reduce([E,En,Em,Eo]),0); ink2=np.where(loin&(np.arange(h)[:,None]>4),np.maximum(E*.55,ss(.9,1.3,ne)*.25),0)
    ink=np.clip(cv2.dilate(ink.astype('f4'),np.ones((2,2)))*1. if u>1.2 else ink,0,1); ink[:4]=0; ink[-4:]=0; ink[:,:4]=0; ink[:,-4:]=0; ink=np.clip(G(ink,(0,0),.75*u)*1.45,0,1)
    fc=C(.70,.79,.82)*np.ones(3); W=[(1500,110,.62,420),(760,48,.66,220),(560,34,.72,150),(330,16,.66,90),(190,8,.6,55),(95,4,.45,30),(45,1.7,.30,16)]
    t=post.TPS; rev=1. if t is None else float(ss(.5,3.7,t)); base_=.00008+.0034*(1-rev)**1.5
    if rev<1: W=[(d,hh*(1+1.1*(1-rev)),1-(1-am)**(1+2.2*(1-rev)),s_) for d,hh,am,s_ in W]
    c=c*(1-ink2[...,None]*.7); c=brume(c,dist,dr,cam,3,.0014,70,fc,W,C(.80,.87,.88),base_); c=c*(1-ink[...,None])+C(.030,.022,.026)*ink[...,None]
    v=np.zeros((h,w)); r=np.random.default_rng(5); tt=0 if t is None else t-5
    for k,(x,y,s_) in enumerate(GOELANDS):   # goelands
        an=r.uniform(-.25,.25); x+=.012*tt*s_+.004*math.sin(tt*.9+k); y+=-.004*tt*s_+.006*math.sin(tt*.7+k*2); x,y,s_=x*w,y*h,s_*17*u; b=math.sin(tt*(5.2+.5*k)+k*1.9)*min(1,max(0,.25+math.sin(tt*.8+k)))
        P=np.array([(-1.5,-.35-.5*b),(-.75,-.62-.12*b),(0,.12*b),(.8,-.72-.12*b),(1.6,-.30-.5*b),(.85,-.42-.12*b),(.12,.20+.12*b),(-.05,.22+.12*b),(-.75,-.36-.12*b)])*s_; P=P@np.array([[np.cos(an),np.sin(an)],[-np.sin(an),np.cos(an)]])+[x,y]; cv2.fillPoly(v,[np.round(P*16).astype(int)],1,cv2.LINE_AA,4)
    v=v*(~near)*(.25+.75*rev); c=c*(1-v[...,None])+C(.97,.97,.95)*.92*v[...,None]
    lx,ly=ecran(np.array(json.load(open(post.CAMF)).get('lan',[0,5.23,2.5]))-cam,M,lens,w,h); X,Y=np.meshgrid(np.arange(w),np.arange(h)); rr=np.hypot(X-lx,Y-ly)/w; c=c+(np.exp(-(rr/.03)**2)*.10)[...,None]*C(1,.75,.4)
    c=bloom(c,.92,.25,w); c=c*C(1.01,1.0,.97); c=sat(c,.95); g=fbm2(X/2.2,Y/2.2,3,2)-.5; return np.clip(srgb(np.clip(c,0,1))+g[...,None]*.022,0,1)
@njit(cache=True,fastmath=True)
def coups(can,hau,ref,ang,imp,X,Y,Ln,Wd,br,jit,seuil,op,u0):
    H,W,_=can.shape; bh,bw=br.shape[1:]; nb=br.shape[0]
    for i in range(len(X)):
        x0,y0=X[i],Y[i]; ix,iy=int(x0),int(y0)
        if ix<0 or iy<0 or ix>=W or iy>=H: continue
        e=0.
        for k in range(3): e+=abs(can[iy,ix,k]-ref[iy,ix,k])
        if e<seuil*(1.6-imp[iy,ix]): continue
        L=Ln*(1-.45*imp[iy,ix])*(.7+.6*jit[i,3]); D=Wd*(1-.30*imp[iy,ix])*(.75+.5*jit[i,4]); t=ang[iy,ix]+(jit[i,5]-.5)*.5; ct,sn=np.cos(t),np.sin(t); R=int(max(L,D)/2+2); b=int(jit[i,6]*nb)%nb
        c0=ref[iy,ix,0]+(jit[i,0]-.5)*.055; c1=ref[iy,ix,1]+(jit[i,1]-.5)*.05; c2=ref[iy,ix,2]+(jit[i,2]-.5)*.06
        for y in range(max(0,iy-R),min(H,iy+R+1)):
            for x in range(max(0,ix-R),min(W,ix+R+1)):
                u=((x-x0)*ct+(y-y0)*sn)/L+.5; v=(-(x-x0)*sn+(y-y0)*ct)/D+.5
                if u<0 or v<0 or u>=1 or v>=1: continue
                q=br[b,int(v*bh),int(u*bw)]
                if q<=.02: continue
                al=min(1.,q*1.5)*op; can[y,x,0]+=(c0-can[y,x,0])*al; can[y,x,1]+=(c1-can[y,x,1])*al; can[y,x,2]+=(c2-can[y,x,2])*al; hau[y,x]+=(q*D*.055/u0-hau[y,x])*al*.8
def pinceaux(n=10,h=48,w=160):
    r=np.random.default_rng(3); o=[]
    for i in range(n):
        s=G(r.random((h,1)),(1,0),.9 if 0 else 1.1); s=cv2.GaussianBlur(r.random((h,1)).astype('f4'),(1,0),0.01,sigmaY=1.3) if 0 else np.convolve(r.random(h),np.ones(3)/3,'same')[:,None]; long=cv2.GaussianBlur(r.random((h,w)).astype('f4'),(0,0),sigmaX=22,sigmaY=.8); long=(long-long.min())/np.ptp(long); u=np.linspace(0,1,w)[None]; v=np.linspace(-1,1,h)[:,None]
        fin=.80+.18*s; env=np.clip(u/.05,0,1)*np.clip((fin-u)/.12,0,1)*np.clip((1-abs(v)**2.5)*2.4,0,1); o.append(np.clip(env*(.45+.55*long+.35*(s-.5)),0,1))
    return np.array(o).astype('f8')
def peindre(I,imp,fl,w):
    h=I.shape[0]; u=w/1920; r=np.random.default_rng(9); br=pinceaux(); can=np.ones_like(I)*C(.125,.105,.085)+(fbm2(*np.meshgrid(np.arange(w)/(90*u),np.arange(h)/(90*u)),4,6)-.5)[...,None]*.05; hau=np.zeros((h,w))
    for (L,D,pas,seu,op,sg) in[(150,46,22,0,.95,14),(84,23,11,.045,.92,6),(52,14,6.5,.055,.92,3),(27,6.8,3.4,.055,.92,1.3),(13,3.4,1.9,.07,.90,.6)]:
        ref=G(I,(0,0),sg*u); g=G(lum(I),(0,0),max(.8,sg*.6)*u); gx=cv2.Sobel(g,cv2.CV_64F,1,0); gy=cv2.Sobel(g,cv2.CV_64F,0,1); k=max(1.5,sg*1.3)*u; a=G(gx*gx,(0,0),k); b=G(gx*gy,(0,0),k); d=G(gy*gy,(0,0),k); co=np.sqrt((a-d)**2+4*b*b); th=.5*np.arctan2(2*b,a-d)+np.pi/2
        f=ss(2e-6,8e-5,co); C2=np.cos(2*th)*f+np.cos(2*fl)*(1-f); S2=np.sin(2*th)*f+np.sin(2*fl)*(1-f); ang=.5*np.arctan2(S2,C2)
        X,Y=np.meshgrid(np.arange(0,w,pas*u),np.arange(0,h,pas*u)); X=X.ravel()+r.normal(0,pas*u*.45,X.size); Y=Y.ravel()+r.normal(0,pas*u*.45,Y.size); p=r.permutation(X.size); coups(can,hau,ref,ang,imp,X[p],Y[p],L*u,D*u,br,r.random((X.size,7)),seu,op,u)
    return can,hau
def st4(w0):
    R,h,w,dr,cam,M,lens,a,hit,dist=base(4,w0); u=w/1920; s=np.minimum(sky(dr,4),6); mu=direct(dr,4); g=np.exp((mu-1)*13)[...,None]
    c=R['rgb']+s*(1-a); fc=C(.034,.056,.055)*(1-g*.6)+C(.105,.055,.018)*g
    W=[(1500,130,.8,420),(760,65,.68,220),(560,32,.68,160),(330,16,.62,90),(190,8,.55,55),(95,4.2,.45,30),(45,1.9,.36,16)]
    c=brume(c,dist,dr,cam,4,.0016,70,fc,W,fc*1.2+.006,.0002)
    lx,ly=ecran(np.array([0,5.23,2.5])-cam,M,lens,w,h); X,Y=np.meshgrid(np.arange(w),np.arange(h)); r=np.hypot(X-lx,Y-ly)/w; c=c+(np.exp(-r/.016)*.6+np.exp(-r/.07)*.13)[...,None]*C(1,.50,.14)
    c=dieu(c,np.minimum(s.mean(-1),1.2)*(1-R['a'])*g[...,0],ecran(SUN[4],M,lens,w,h),.8,(1,.62,.25)); c=film(c*1.22); c=vign(c,.62,.55,.52); c=srgb(sat(c,1.12))
    c=np.clip(c+ (c-G(c,(0,0),2.2*u))*.9,0,1)
    im=((R['ob']==2)|(R['ob']==3))*1.+(R['ob']==6)*.9+((R['ob']==1)*.45)+(np.exp(-(np.hypot(X-lx,Y-ly)/w/.05)**2))*.5; im=np.clip(G(im.astype('f8'),(0,0),5*u),0,1)
    fl=(fbm2(X/(420*u),Y/(300*u),3,8)-.5)*2.4+np.where(dr[...,2]<0,0,.15); can,ha=peindre(c,im,fl,w)
    ha=G(ha,(0,0),.7*u); gx=cv2.Sobel(ha,cv2.CV_64F,1,0,ksize=3)/8; gy=cv2.Sobel(ha,cv2.CV_64F,0,1,ksize=3)/8; lu=np.clip((gx*.7+gy*.7)*.8,-.30,.30)
    to=np.sin(X*2*np.pi/(3.4*u))*np.sin(Y*2*np.pi/(3.4*u))*.010; o=can*(1+lu[...,None]*.42)+to[...,None]*(.4+can)+np.maximum(lu,0)[...,None]*.03; return np.clip((o-.5)*1.06+.5+.0,0,1)
