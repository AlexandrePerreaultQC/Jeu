from util import *
import sys,time
from sky import envmap,SUN
st=int(sys.argv[1]); w=int(sys.argv[2]); spp=int(sys.argv[3]); t0=time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('base.blend')); sc=bpy.context.scene; CAMO=sc.camera
grp={}
for o in sc.objects:
    if 'groupe' in o: grp.setdefault(o['groupe'],[]).append(o)
def bsdf(m): return next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
def mats(*g):
    r={}
    for k in g:
        for o in grp.get(k,[]):
            for m in o.data.materials:
                if m: r[m.name]=m
    return r.values()
def grade(m,mul=(1,1,1),sat=1.,gam=1.):
    b=bsdf(m); i=b.inputs['Base Color']; nt=m.node_tree
    if not i.is_linked: c=i.default_value; L=sum(c[:3])/3; i.default_value=[max(0,(L+(c[k]-L)*sat))**gam*mul[k] for k in range(3)]+[1]; return
    src=i.links[0].from_socket; h=nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=sat; g=nt.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value=gam; x=nt.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[7].default_value=(*mul,1)
    nt.links.new(src,h.inputs['Color']); nt.links.new(h.outputs[0],g.inputs[0]); nt.links.new(g.outputs[0],x.inputs[6]); nt.links.new(x.outputs[2],i)
def lamp(p,col,e,r=.08):
    l=bpy.data.lights.new('l','POINT'); l.energy=e; l.color=col; l.shadow_soft_size=r; o=bpy.data.objects.new('l',l); o.location=p; sc.collection.objects.link(o)
def area(p,at,col,e,size):
    l=bpy.data.lights.new('a','AREA'); l.energy=e; l.color=col; l.size=size; o=bpy.data.objects.new('a',l); o.location=p; o.rotation_euler=(Vector(at)-Vector(p)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_glossy=False; sc.collection.objects.link(o)
def glow(names,s,groups=('chateau','bateau'),col=None):
    for m in mats(*groups):
        if m.name.startswith(names):
            b=bsdf(m); i=b.inputs['Base Color']
            if b and i.is_linked and not col: m.node_tree.links.new(i.links[0].from_socket,b.inputs['Emission Color'])
            elif col:
                for l in list(b.inputs['Emission Color'].links): m.node_tree.links.remove(l)
                b.inputs['Emission Color'].default_value=(*col,1)
            for l in list(b.inputs['Emission Strength'].links): m.node_tree.links.remove(l)
            b.inputs['Emission Strength'].default_value=s
def rough(k,*g):
    for m in mats(*g):
        r=bsdf(m).inputs['Roughness']
        if not r.is_linked: r.default_value*=k
        else:
            nt=m.node_tree; x=nt.nodes.new('ShaderNodeMath'); x.operation='MULTIPLY'; x.inputs[1].default_value=k; nt.links.new(r.links[0].from_socket,x.inputs[0]); nt.links.new(x.outputs[0],r)
def eau(deep,ro=None,ec=(.75,.8,.8)):
    m=next(iter(mats('eau'))); mx=[n for n in m.node_tree.nodes if n.type=='MIX'][0]; mx.inputs[6].default_value=(*deep,1); mx.inputs[7].default_value=(*ec,1)
    if ro: [n for n in m.node_tree.nodes if n.type=='MAP_RANGE'][0].inputs[3].default_value=ro
def flat_normals():
    for m in bpy.data.materials:
        if m.node_tree and bsdf(m):
            for l in list(bsdf(m).inputs['Normal'].links): m.node_tree.links.remove(l)
E_=envmap(st); im=bpy.data.images.new('ciel',E_.shape[1],E_.shape[0],float_buffer=True); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(np.dstack([E_,np.ones(E_.shape[:2])]).astype('f').ravel())
W=bpy.data.worlds.new('w'); sc.world=W; W.use_nodes=True; nt=W.node_tree; bg=nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground'); te=nt.nodes.new('ShaderNodeTexEnvironment'); te.image=im; nt.links.new(te.outputs[0],bg.inputs[0])
S=Vector(SUN[st]); srot=(S).to_track_quat('Z','Y').to_euler()
LAN=[Vector((0,5.23,2.60))]    # lanterne de proue
if st==1:
    sun(srot,5.2,.012,(1,.74,.42)); area((-3,-6,7),(0,3,1.8),(.65,.8,1),260,5); glow(('vitrail','lueur'),3); lamp(LAN[0],(1,.6,.25),25)
    for i in bpy.data.images:
        if i.name=='ciel' or not i.size[0]: continue
        if i.name.endswith('_n'): i.scale(128,128); continue
        W_,H_=i.size; a=np.empty(W_*H_*4,'f'); i.pixels.foreach_get(a); a=a.reshape(H_,W_,4); n=400 if W_>=2048 else 300 if i.name[0].isdigit() else 300 if i.name.startswith('signe') else 88; k=W_/n; ix=(np.arange(n)*k+k/2).astype(int); iy=(np.arange(max(1,int(H_/k)))*k+k/2).astype(int); b=a[iy][:,ix]
        q=np.round(b[...,:3]**(1/2.2)*22)/22 if not i.is_float else b[...,:3]; b=np.dstack([np.round(b[...,:3]*26)/26,b[...,3]]); i.scale(b.shape[1],b.shape[0]); i.pixels.foreach_set(b.astype('f').ravel()); i.update(); i.pack()
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else []):
            if n.type=='TEX_IMAGE' and not n.image.name.endswith('_n'): n.interpolation='Closest'
            if n.type=='NORMAL_MAP': n.inputs['Strength'].default_value=.4
    for k,r in(('terre',.045),('arbres',1),('heros',.35),('ami',.35)):
        for o in grp[k]:
            if r<1: d=o.modifiers.new('d','DECIMATE'); d.ratio=r if not o.name.startswith('cape') else .5
            if k in('terre',): o.data.polygons.foreach_set('use_smooth',[False]*len(o.data.polygons))
    for m in mats('terre','arbres'): grade(m,(1.25,1.25,1.0),1.35)
    for m in mats('bateau','heros','ami'): grade(m,(1.15,1.1,1.0),1.2)
    eau((.012,.060,.075),.10)
elif st==2:
    sun(srot,.55,.03,(1,.25,.10)); area((-5,8.5,6.5),(0,3,1.8),(.42,.58,.90),4200,1.6); area((7,-5,3.2),(0,3,1.5),(.42,.46,.6),480,4); glow(('vitrail','lueur'),16,('chateau',),(1,.16,.03)); glow(('lueur',),14,('bateau',),(1,.42,.10)); lamp(LAN[0],(1,.42,.12),190,.06); lamp((-.75,3.0,1.0),(1,.36,.08),9,.12)
    for m in mats('bateau','heros','ami'): grade(m,(.92,.80,.74),.62,1.25)
    for m in mats('terre','arbres','chateau'): grade(m,(.55,.52,.55),.3,1.2)
    rough(.55,'bateau','heros','ami'); eau((.004,.006,.009),.09,(.17,.17,.18))
elif st==3:
    flat_normals(); sun(srot,3.2,.01,(1,.95,.85)); area((-5,-7,8),(0,3,1.8),(.7,.85,1),140,6); glow(('vitrail',),.6); 
    for m in mats('arbres'): grade(m,(1,1.1,1),1.0)
    eau((.02,.09,.13),.12)
else:
    sun(srot,1.9,.03,(1,.66,.34)); area((-5,8.5,7),(0,3,1.8),(.45,.74,.62),1700,2.0); area((6,-6,4),(0,3,1.5),(.70,.60,.45),420,4); glow(('vitrail','lueur'),2.2,('chateau',),(1,.46,.10)); glow(('lueur',),10,('bateau',),(1,.55,.16)); lamp(LAN[0],(1,.52,.18),130,.06)
    for m in mats('bateau','heros','ami'): grade(m,(1,.92,.80),.85,1.08)
    for m in mats('terre','arbres','chateau'): grade(m,(.75,.80,.78),.6)
    eau((.008,.024,.026),.10,(.26,.33,.30))
cycles(w,w*9//16,spp); sc.render.film_transparent=True; sc.cycles.sample_clamp_indirect=4; sc.cycles.sample_clamp_direct=8; sc.cycles.max_bounces=4; sc.view_settings.view_transform='Standard'
v=bpy.context.view_layer; v.use_pass_position=v.use_pass_normal=v.use_pass_diffuse_color=v.use_pass_object_index=v.use_pass_material_index=v.use_pass_ambient_occlusion=True
for i,m in enumerate(sorted(bpy.data.materials,key=lambda m:m.name)): m.pass_index=i+1
s_=sc.render.image_settings
try: s_.media_type='MULTI_LAYER_IMAGE'
except Exception as e: print(e)
s_.file_format='OPEN_EXR_MULTILAYER'; s_.color_depth='32'; sc.render.use_motion_blur=False
f=os.path.abspath(f'r/{st}_{w}.exr')
if len(sys.argv)>4: f=f.replace('.exr','_v.exr'); rr=sc.render; rr.use_border=True; rr.use_crop_to_border=False; rr.border_min_x,rr.border_max_x,rr.border_min_y,rr.border_max_y=.22,.42,.80,1.0
sc.render.filepath=f; sc.render.filepath=f; os.makedirs('r',exist_ok=True); print('pret',time.time()-t0); bpy.ops.render.render(write_still=True)
import json; Mw=CAMO.matrix_world; json.dump({'cam':list(Mw.translation),'R':[list(r) for r in Mw.to_3x3()],'lens':CAMO.data.lens},open('r/cam.json','w')); print('fini',time.time()-t0)
