# (dessines a l'envers, parce que post5.py retourne l'image a la fin : la flotte avance vers la droite)
# les blasons que les joueurs choisissent (Cosmetics.CRESTS, src/game/cosmetics.gd), poses sur la voile du grand navire, cote poupe
from util import *
import re
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
BORD=(.08,.06,.05); CHAMP=.87; DEMI=(1.50,1.80); CENTRE=(0.,10.31)      # comme body_parts.gd : bord, part du champ ; taille et place sur la voile (m)
def lire(path='cosmetics.gd'):
    s=open(path,encoding='utf8').read(); s=s[s.index('const CRESTS'):]; f=s[:s.index('\n}')]; V=lambda t:[tuple(map(float,m)) for m in re.findall(r'Vector2\((-?[\d.]+), (-?[\d.]+)\)',t)]; o={}
    for m in re.finditer(r'"(\w+)": \{"name": "[^"]+", "field": Color\(([^)]+)\), "ink": Color\(([^)]+)\), "shapes": \[(.*?)\]\]\}',f,re.S):
        o[m[1]]=dict(champ=tuple(map(float,m[2].split(','))),encre=tuple(map(float,m[3].split(','))),formes=[V(t) for t in re.split(r'\],',m[4])])
    e=s[s.index('const ESCUTCHEON'):]; return o,V(e[:e.index(')]')+1])
def lin(c):
    g=sum(c)/3; c=[(x*.86+g*.14)*.86 for x in c]      # teinture un peu passee, comme la toile
    return tuple(x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4 for x in c)
def mat_(n,c):
    m=bpy.data.materials.new('blason_'+n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*lin(c),1); b.inputs['Roughness'].default_value=.95; return m
def effacer(voile,rayon=2.1):
    """retire le chateau dore du medaillon, garde l'anneau ; sans rayon, retire toute la dorure (le fanion)."""
    import bmesh
    bm=bmesh.new(); bm.from_mesh(voile.data); nm=[m.name.split('.')[0] for m in voile.data.materials]; X=[f for f in bm.faces if nm[f.material_index]=='dorure' and (rayon is None or math.hypot(f.calc_center_median().x-CENTRE[0],f.calc_center_median().z-CENTRE[1])<rayon)]; bmesh.ops.delete(bm,geom=X,context='FACES'); bm.to_mesh(voile.data); bm.free()
def poser(voile,nom,table,ecu):
    me=voile.data; nm=[m.name.split('.')[0] for m in me.materials]; T=BVHTree.FromPolygons([v.co for v in me.vertices],[p.vertices[:] for p in me.polygons if nm[p.material_index] in('laine','toile')]); b=table[nom]; V,F,I=[],[],[]
    # surface lisse qui epouse la toile sans la traverser : les trois couches restent paralleles
    base=lambda x,z:np.array([x**a*z**c for a in range(5) for c in range(5-a)]); G=[(x,z) for x in np.linspace(-1.6,1.6,23) for z in np.linspace(-1.9,1.9,27)]
    Y=np.array([T.ray_cast(Vector((CENTRE[0]+x,0,CENTRE[1]+z)),Vector((0,1,0)))[0].y for x,z in G]); B=np.array([base(*g) for g in G]); K=np.linalg.lstsq(B,Y,rcond=None)[0]; marge=float((B@K-Y).max())
    def forme(P,g,mi,ec):
        P=[Vector((-x*g*DEMI[0],y*g*DEMI[1],0)) for x,y in P]; pile=[[P[i] for i in t] for t in tessellate_polygon([P])]
        while pile:
            t=pile.pop(); L=[(t[(i+1)%3]-t[i]).length for i in range(3)]; k=int(np.argmax(L))
            if L[k]>.16: q=(t[k]+t[(k+1)%3])/2; pile+=[[t[k],q,t[(k+2)%3]],[q,t[(k+1)%3],t[(k+2)%3]]]; continue
            n=len(V)
            for p in t: V.append((CENTRE[0]+p.x,float(base(p.x,p.y)@K)-marge-ec,CENTRE[1]+p.y))
            F.append((n,n+1,n+2)); I.append(mi)
    forme(ecu,1,0,.02); forme(ecu,CHAMP,1,.045)
    for k,s in enumerate(b['formes']): forme(s,CHAMP*.86,2,.07+.004*k)
    m=bpy.data.meshes.new('blason'); m.from_pydata(V,[],F); [m.materials.append(x) for x in (mat_('bord_'+nom,BORD),mat_('champ_'+nom,b['champ']),mat_('encre_'+nom,b['encre']))]; m.polygons.foreach_set('material_index',I); m.update(); o=bpy.data.objects.new('blason_'+nom,m); bpy.context.scene.collection.objects.link(o); o.pass_index=1; return o
