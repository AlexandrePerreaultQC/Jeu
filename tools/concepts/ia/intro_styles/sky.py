import numpy as np
exec(open('land.py').read().split('def mesh')[0])
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def unit(az,el): a,e=np.radians(az),np.radians(el); return np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)])
C=lambda *c:np.array(c,float)
def clouds(d,scale,seed,cover,stretch=1.):
    z=np.maximum(d[...,2],.0)+.10; x=d[...,0]/z*scale; y=d[...,1]/z*scale*stretch
    w=fbm2(x*.6+5,y*.6,4,seed+20); n=fbm2(x+w*1.3,y+w*1.1,7,seed); return ss(cover,cover+.24,n),n
SUN={1:unit(108.5,15.5),2:unit(111,14),3:unit(62,24),4:unit(116,7)}
def sky(d,st):
    """couleur du ciel (lineaire) dans la direction d, pour chaque style."""
    s=SUN[st]; mu=np.clip((d*s).sum(-1),-1,1); h=np.clip(d[...,2],0,1); e=np.asarray
    g=lambda k:np.exp((mu-1)*k)[...,None]; H=h[...,None]
    if st==1:
        c=C(.95,.72,.42)*np.exp(-H*9)+C(.20,.42,.62)*(1-np.exp(-H*5)); c=c+C(1.5,.78,.28)*g(9)*.75+C(4,2.6,1.2)*g(90)+C(30,22,12)*g(3500)
        a,n=clouds(d,1.1,4,.50); lit=C(1.3,.80,.50)*(1+2.2*g(14))+0*H; sh=C(.34,.38,.50); q=ss(.5,.85,n)[...,None]; cl=lit*(1-q)+sh*q; c=c*(1-a[...,None]*.8)+cl*a[...,None]*.8
    elif st==2:
        c=C(.050,.030,.030)*np.exp(-H*5)+C(.010,.014,.022); c=c+C(.95,.12,.035)*g(11)*.55+C(1.6,.32,.10)*g(60)*.6
        a,n=clouds(d,1.3,9,.40); q=ss(.42,.75,n)[...,None]; cl=C(.075,.055,.058)*(1-q)+C(.008,.009,.012)*q+C(1.2,.14,.03)*g(16)*(1-q)*.9; c=c*(1-a[...,None]*.9)+cl*a[...,None]*.9
    elif st==3:
        c=C(.62,.74,.78)*np.exp(-H*5.5)+C(.16,.34,.52)*(1-np.exp(-H*3.4)); c=c+C(.35,.28,.15)*g(5)
    else:
        c=C(.17,.17,.12)*np.exp(-H*7)+C(.028,.062,.075)*(1-np.exp(-H*6)); c=c+C(.42,.22,.07)*g(18)*.7+C(.8,.5,.2)*g(120)*.45
        a,n=clouds(d,1.2,14,.46); q=ss(.45,.8,n)[...,None]; cl=C(.17,.17,.14)*(1-q)+C(.022,.034,.042)*q+C(.7,.36,.12)*g(20)*(1-q)*.7; c=c*(1-a[...,None]*.75)+cl*a[...,None]*.75
        az=np.degrees(np.arctan2(d[...,1],d[...,0])); el=np.degrees(np.arcsin(np.clip(d[...,2],-1,1)))   # aurore
        for k,(b,am,ph,w) in enumerate([(15,3.2,0,.9),(21,4.2,2,.6)]):
            y0=b+am*np.sin(az*.11+ph)+1.6*np.sin(az*.31+ph*2); t=el-y0; ray=.45+.55*fbm2(az*.9,el*.03+k,4,30+k); I=np.where(t>0,np.exp(-t/7.5),np.exp(t/.7))*ray*w
            c=c+I[...,None]*(C(.05,.55,.32)*np.exp(-np.maximum(t,0)/6)[...,None]+C(.10,.08,.22)*(1-np.exp(-np.maximum(t,0)/9))[...,None])
    return c
def envmap(st,w=2048):
    u=(np.arange(w)+.5)/w; v=(np.arange(w//2)+.5)/(w//2); az=(.5-u)*2*np.pi; el=(v-.5)*np.pi    # blender : u=.5 -> +x?  voir style.py
    A,E=np.meshgrid(az,el); d=np.stack([np.cos(E)*np.cos(A),np.cos(E)*np.sin(A),np.sin(E)],-1); c=sky(d,st)
    c=np.where(d[...,2:]<0,sky(np.stack([d[...,0],d[...,1],np.zeros_like(E)],-1),st)*.5,c); return np.minimum(c,40)
