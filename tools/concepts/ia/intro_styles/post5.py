# python post5.py <dossier> <largeur> <cadrages> : finition anime au couchant (meme trait et memes aplats que post34.st3, autres couleurs)
import post,json,sys
from post34 import *
import sky5
SO=sky5.SOLEIL
def ciel5(dr,h,w):
    s=sky5.ciel(dr); mu=np.clip((dr*SO).sum(-1),-1,1); an=np.degrees(np.arccos(mu)); az=np.degrees(np.arctan2(dr[...,1],dr[...,0])); el=np.degrees(np.arcsin(np.clip(dr[...,2],-1,1)))
    disc=ss(2.35,2.28,an)[...,None]; s=s*(1-disc)+C(1.,.90,.62)*disc; halo=ss(4.6,4.4,an)[...,None]*(1-disc); s=s+C(.20,.13,.05)*halo; halo=ss(8.2,7.9,an)[...,None]*(1-disc); s=s+C(.10,.055,.02)*halo
    for k,(b,hh,sc,op) in enumerate([(17,7,26,.85),(12.5,3.4,20,.9),(7.5,2.2,16,.85),(4.2,1.5,11,.8)]):      # bancs de nuages etires, eclaires par dessous
        X=az/sc+k*9.7+3; big=fbm2(X*1.1,0*X+k,3,60+k); n=fbm2(X*2.2,el/sc*9+k,6,70+k); f=1-np.abs(el-b-hh*(big-.5)*1.6)/(hh*(.25+big)); f=f+(n-.5)*2.0; m=ss(.28,.36,f)*op; n2=fbm2(X*2.2,(el-.55)/sc*9+k,6,70+k); bas=ss(-.01,.05,(n-n2)+.16*(b+hh*(big-.5)*1.6-el)/hh)
        pr=np.exp(-(an/24)**2)[...,None]; lit=C(.80,.36,.20)*(1-pr)*.8+C(1.0,.62,.27)*pr; sh=C(.17,.10,.20)*(1-pr)+C(.46,.18,.17)*pr; col=lit*bas[...,None]+sh*(1-bas[...,None]); s=s*(1-m[...,None])+col*m[...,None]
    return kuwa(s,max(3,w//320))
def st5(w0):
    R,h,w,dr,cam,M,lens,a,hit,dist=base(3,w0); J=json.load(open(post.CAMF)); u=w/1920; ob,ma=R['ob'],R['ma']; alb=np.clip(R['alb'],.004,1); rgb=R['rgb']; near=(ob>=1)&(ob<=3); eau_=ob==4; loin=ob>=5
    key=ob*1000+ma; f=regions(alb,key,dist); a0=cv2.bilateralFilter(alb.astype('f4'),0,.06,6*u+1).astype('f8'); al=a0*.5+f*.5
    met=lum(alb)<.02; al=np.where(met[...,None],np.maximum(al,cv2.bilateralFilter(rgb.astype('f4'),0,.1,5*u+1)*.7),al)
    L=lum(rgb)/np.maximum(lum(alb),.02); L=cv2.bilateralFilter(np.clip(L,0,4).astype('f4'),0,.5,3.2*u+.8).astype('f8'); md=np.median(L[near]) if near.any() else .4
    lit=ss(.80,.95,L)[...,None]; deep=(1-ss(md*.45,md*.6,L))[...,None]; al=np.clip(al,0,1)**.84
    c=al*(lit*C(1.75,1.12,.66)+(1-lit)*C(.66,.52,.60))*(1-.40*deep)
    vo=np.isin(ma,J['voile'])&near; c=np.where(vo[...,None],al*(C(1.45,.92,.55)*(.72+.28*lit)),c); c=sat(c,1.08)*1.10
    t=np.where(loin[...,None],np.clip(al,.02,1)*(ss(.8,1.0,L)[...,None]*C(1.7,.95,.55)+(1-ss(.8,1.0,L)[...,None])*C(.40,.27,.44)),0); t=kuwa(t,max(3,int(5*u))); c=np.where(loin[...,None],t,c)
    az=np.degrees(np.arctan2(dr[...,1],dr[...,0])); da=az-sky5.SAZ; mu=np.clip((dr*SO).sum(-1),-1,1); pr=np.exp(-(np.degrees(np.arccos(mu))/20)**2)
    e=lum(rgb); e=G(e,(0,0),1.5*u); m=G(e,(0,0),90*u); q=e/(m+1e-6); D=ss(25,520,dist)[...,None]; ch=np.exp(-(da/(3.4+30/np.maximum(dist,30)*6))**2)
    T1=ss(.74,.80,q)[...,None]; T2=ss(1.10,1.17,q)[...,None]; T3=ss(1.50,1.62,q-.34*ch*0)[...,None]
    s=C(.022,.040,.092)*(1-T1)+C(.055,.075,.150)*T1; s=s*(1-T2)+C(.30,.17,.20)*T2; s=s*(1-T3)+C(.90,.47,.25)*T3; s=s*(1-D*.55)+C(.36,.20,.23)*D*.55
    gl=(ss(.98,1.06,q)*ch)[...,None]; gl=ss(.30,.42,gl); s=s*(1-gl)+C(1.05,.66,.30)*gl; gl=ss(.45,.55,(ss(1.25,1.4,q)*ch)[...,None]); s=s*(1-gl)+C(1.1,.92,.62)*gl
    fo=ss(.30,.36,G(alb[...,2]-alb[...,0]*.2,(0,0),1.0*u))[...,None]; s=s*(1-fo)+(C(.66,.52,.58)*(1-pr[...,None]*.7)+C(1.05,.80,.56)*pr[...,None]*.7)*fo; c=np.where(eau_[...,None],s,c)
    c=np.where(hit[...,None],c,0); sk=ciel5(dr,h,w); c=np.where(hit[...,None],c,sk)
    def saut(x,k):
        o=0
        for dx,dy in((1,0),(0,1),(1,1),(1,-1)): o=np.maximum(o,abs(x-np.roll(x,(dy,dx),(0,1))))
        return o
    ld=np.log(dist); E=ss(.05,.10,saut(ld,1)); N=R['n']; ne=np.zeros((h,w))
    for i in range(3): ne=np.maximum(ne,saut(G(N[...,i],(0,0),.7*u+.01),1))
    fin=ss(420,90,dist); En=ss(.50,.85,ne)*.62; Em=(saut(ma.astype(float),1)>0)*.50; Eo=(saut(ob.astype(float),1)>0)*1.
    ink=np.where(near|np.roll(near,1,0)|np.roll(near,1,1),np.maximum.reduce([E*.9,En,Em,Eo])*(.35+.65*fin),0); ink2=np.where(loin&(np.arange(h)[:,None]>4),np.maximum(E*.55,ss(.9,1.3,ne)*.25),0)
    ink[:4]=0; ink[-4:]=0; ink[:,:4]=0; ink[:,-4:]=0; ink=np.clip(G(ink,(0,0),.75*u)*1.30,0,1)
    p2=pr[...,None]; fc=C(.56,.33,.36)*(1-p2)+C(1.02,.62,.32)*p2; nc=C(.66,.40,.40)*(1-p2)+C(1.05,.70,.40)*p2; W=[(1500,120,.50,420),(760,46,.58,220),(540,26,.58,150),(300,11,.38,90),(190,5,.25,55)]
    c=c*(1-ink2[...,None]*.7); c=brume(c,dist,dr,cam,3,.00058,70,fc,W,nc,.00003); c=c*(1-ink[...,None])+C(.045,.022,.035)*ink[...,None]
    vi=(np.isin(ma,J['vitrail'])&loin).astype('f8'); vi=np.clip(G(vi,(0,0),1.2*u)*1.6,0,1)[...,None]; c=c*(1-vi)+C(1.25,.78,.30)*vi
    X,Y=np.meshgrid(np.arange(w),np.arange(h)); v=np.zeros((h,w))
    for k,(x,y,s_,b) in enumerate(OISEAUX):
        x,y,s_=x*w,y*h,s_*17*u; P=np.array([(-1.5,-.35-.5*b),(-.75,-.62-.12*b),(0,.12*b),(.8,-.72-.12*b),(1.6,-.30-.5*b),(.85,-.42-.12*b),(.12,.20+.12*b),(-.05,.22+.12*b),(-.75,-.36-.12*b)])*s_+[x,y]; cv2.fillPoly(v,[np.round(P*16).astype(int)],1,cv2.LINE_AA,4)
    v=(v*(~near))[...,None]; c=c*(1-v)+C(.13,.06,.09)*v
    c=bloom(c,.95,.30,w,(1,.8,.55)); c=vign(c,.30,.45,.45); g=fbm2(X/2.2,Y/2.2,3,2)-.5; return np.clip(srgb(np.clip(c,0,1))+g[...,None]*.022,0,1)
OISEAUX=[(.545,.150,1.3,.4),(.588,.105,1.0,-.3),(.515,.085,.8,.8),(.630,.065,.7,-.6),(.662,.118,.7,.1)]
if __name__=='__main__':
    D,w=sys.argv[1],int(sys.argv[2])
    for k in sys.argv[3:]: post.SRC=f'{D}/{k}.exr'; post.CAMF=f'{D}/{k}.json'; post.TPS=5.; cv2.imwrite(f'{D}/{k}.png',(np.clip(st5(w),0,1)*255+.5).astype('u1')[:,::-1,::-1])
