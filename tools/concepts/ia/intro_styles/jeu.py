from figs import *
exec(open("land.py").read())
def lisse(a,b,t): x=min(max((t-a)/(b-a),0),1); return x*x*x*(x*(x*6-15)+10)
# --- mains : repere du bras pendant (doigts vers le bas, paume contre la cuisse, pouce devant)
MG=Matrix(((0,0,1,.300-.838),(0,1,0,-.012),(-1,0,0,.905+.175),(0,0,0,1)))
def poing(o,c):
    for v in o.data.vertices:
        p=MG@Vector((v.co.x*c,v.co.y,v.co.z)); v.co=(p.x*c,p.y,p.z)
    o.data.update()
def main_ouverte(nom,c,m):
    D=np.load('main.npz'); V=D['V']; F=D['F']; q=np.stack([V[:,2]*c,V[:,1],-V[:,0]],-1)+[.300*c,.012,.802]
    F=[tuple(x[:3]) if x[2]==x[3] else tuple(x) for x in F.tolist()]
    if c<0: F=[x[::-1] for x in F]
    me=bpy.data.meshes.new(nom); me.from_pydata(q.tolist(),[],F); me.materials.append(m); me.update(); o=bpy.data.objects.new(nom,me); bpy.context.scene.collection.objects.link(o); return o
def moignon(o):   # le bout de bras cache sous la manche, d'une autre couleur
    import bmesh
    for n in('avant_bras_d','avant_bras_g'):
        q=o[n]; ids={i for i,m in enumerate(q.data.materials) if m.name.startswith('derme')}; bm=bmesh.new(); bm.from_mesh(q.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in ids and min(v.co.z for v in f.verts)<.905],context='FACES'); bm.to_mesh(q.data); bm.free()
PEAU=(.60,.40,.30)
def heros():
    R=[('laine_tunique',(.09,.15,.23)),('laine_galon',(.45,.36,.18)),('laine_braie',(.12,.11,.10)),('poil',(.05,.035,.025)),('meche',(.05,.035,.025)),('derme',(1,.76,.62)),('cuir',(.75,.62,.5))]
    A=person('m/73-1h.glb','m/74-1_h_longs.glb','m/67-1.glb',('casque','sac','poing_g'),R); poing(A['poing'],1); A['poing_g']=main_ouverte('poing_g',-1,mat('derme_posee_a',PEAU,.7)); return A
def ami():
    R=[('laine_tunique',(.27,.085,.045)),('laine_galon',(.5,.4,.22)),('lin',(.46,.42,.34)),('poil',(.40,.12,.03)),('meche',(.40,.12,.03)),('derme',(1,.78,.66))]
    B=person('m/73-3h.glb','m/74-3_h_longs.glb','m/67-3.glb',('casque','poing'),R); poing(B['poing_g'],-1); B['poing']=main_ouverte('poing',1,mat('derme_posee_b',PEAU,.7)); return B
def paume(F,U):
    """rotation d'une main : doigts vers F, dos de la main vers U."""
    F=Vector(F).normalized(); U=Vector(U); U=(U-F*U.dot(F)).normalized(); return Matrix((U,(-F).cross(U),-F)).transposed()
def mix(A,B,k): return A.to_quaternion().slerp(B.to_quaternion(),k).to_matrix()
def respire(t,ph): return math.sin(2*math.pi*(t/3.6)+ph)
def pose_heros(t,rep):
    root=Matrix.Translation((.42,3.62,.60))@rot('Z',-14); b=respire(t,0); f=Fig(root,rep); f.fixed=set()
    vers=lisse(1.9,3.1,t); clin=lisse(4.9,5.6,t)*(1-lisse(6.7,7.6,t))      # il se tourne vers le chateau, puis un regard a son ami
    f.loc['chest']=rot('Z',-10+3*vers-7*clin)@rot('X',-6+1.0*b+1.5*vers)
    f.loc['head']=rot('Z',-26+15*vers-24*clin)@rot('X',4+5*(1-vers)-.6*b-3*vers); f.fk(); W=root.to_3x3()
    f.ik('thigh_d','shin_d','foot_d',root@Vector((.17,.44,.42)),root@Vector((.35,1.5,.7)),W@Matrix.Rotation(.12,3,'X'))
    f.ik('thigh_g','shin_g','foot_g',root@Vector((-.15,-.12,.077)),root@Vector((-.3,1.5,.4)),W)
    f.ik('arm_d','fore_d','hand_d',root@Vector((.41,.13,.985+.004*b)),root@Vector((.9,-.7,1.0)))
    f.ik('arm_g','fore_g','hand_g',MAIN_PROUE[0],root@Vector((-.9,-.1,.7)),paume(*MAIN_PROUE[1:])); return f
MAIN_PROUE=(Vector((.27,4.21,1.845)),(-.12,1,-.16),(0,-.1,-1))
def pose_ami(t,rep,f):
    root=Matrix.Translation((.03,3.08,.60))@rot('Z',-22); b=respire(t,1.4); g=Fig(root,rep); g.fixed=set()
    va=lisse(2.9,4.15,t); regard=lisse(2.3,3.1,t)*(1-lisse(4.3,5.0,t)); hoche=lisse(5.7,6.0,t)*(1-lisse(6.05,6.6,t))
    tape=math.exp(-((t-4.25)/.09)**2)
    g.loc['chest']=rot('Z',-2-6*va)@rot('X',-2+1.0*b-3*va); g.loc['head']=rot('Z',-34+10*regard+8*lisse(6.4,7.4,t))@rot('X',-3+5*(1-lisse(1.5,2.6,t))-13*hoche-.6*b); g.fk(); W=root.to_3x3()
    # la main se pose sur le dessus de l'epaule, doigts vers l'avant
    C=f.G['chest']; c3=C.to_3x3(); sh=C@Vector((.220,.005,1.532-.010*tape)); bas=root@Vector((.37,.10,.93)); haut=C@Vector((.36,-.38,1.60)); k=va
    p=bas*(1-k)**2+haut*2*k*(1-k)+sh*k*k; q=mix(W@Matrix.Rotation(.25,3,'X'),paume(c3@Vector((-.06,1,-.42)),c3@Vector((.10,.35,1))),lisse(.15,1,va))
    g.ik('thigh_d','shin_d','foot_d',root@Vector((.15,.10,.077)),root@Vector((.3,1.5,.4)),W); g.ik('thigh_g','shin_g','foot_g',root@Vector((-.16,-.10,.077)),root@Vector((-.3,1.5,.4)),W@Matrix.Rotation(.35,3,'Z'))
    g.ik('arm_d','fore_d','hand_d',p,root@(Vector((.9,-.7,1.0))*(1-va)+Vector((1.0,.1,.75))*va),q)
    g.ik('arm_g','fore_g','hand_g',root@Vector((-.40,.12,.96)),root@Vector((-.9,-.6,1.0))); return g
