# le ciel du couchant, pour la deuxieme image de chargement
from sky import *
SAZ,SEL=101.5,8.5; SOLEIL=unit(SAZ,SEL)
def ciel(d):
    mu=np.clip((d*SOLEIL).sum(-1),-1,1); H=np.clip(d[...,2],0,1)[...,None]; g=lambda k:np.exp((mu-1)*k)[...,None]
    c=C(.88,.36,.15)*np.exp(-H*6.)+C(.36,.13,.19)*np.exp(-((H-.22)/.15)**2)*.8+C(.050,.065,.18)*(1-np.exp(-H*4.2)); return c+C(.62,.27,.07)*g(8)*.5+C(.5,.28,.08)*g(60)*.5
def envmap(w=2048):
    u=(np.arange(w)+.5)/w; v=(np.arange(w//2)+.5)/(w//2); az=(.5-u)*2*np.pi; el=(v-.5)*np.pi; A,E=np.meshgrid(az,el); d=np.stack([np.cos(E)*np.cos(A),np.cos(E)*np.sin(A),np.sin(E)],-1); mu=(d*SOLEIL).sum(-1)
    c=ciel(d)+C(26,15,7)*np.exp((mu-1)*2500)[...,None]; return np.where(d[...,2:]<0,ciel(np.stack([d[...,0],d[...,1],0*E],-1))*.5,c)
