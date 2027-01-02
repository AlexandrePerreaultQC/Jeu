import bpy,math,os,numpy as np
from mathutils import Vector,Matrix
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def load(f,names=None):
    a=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); r=[o for o in bpy.data.objects if o not in a]
    for o in r:
        if o.type=='MESH':
            if o.data.users>1: o.data=o.data.copy()
            m=o.matrix_world.copy(); o.parent=None; o.data.transform(m); o.matrix_world=Matrix()
    return {o.name.split('.')[0]:o for o in r if o.type=='MESH'}
def cam(loc,at,lens=35):
    c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); bpy.context.scene.collection.objects.link(o)
    o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); c.lens=lens; c.clip_end=20000; bpy.context.scene.camera=o; return o
def cycles(w,h,s,denoise=True):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=s; sc.cycles.device='CPU'; sc.cycles.use_denoising=denoise
    sc.render.resolution_x=w; sc.render.resolution_y=h; sc.render.resolution_percentage=100; sc.cycles.max_bounces=5; sc.cycles.transparent_max_bounces=12
    sc.render.threads_mode='AUTO'; return sc
def sun(rot,e,ang=.02,col=(1,1,1)):
    l=bpy.data.lights.new('s','SUN'); l.energy=e; l.angle=ang; l.color=col; o=bpy.data.objects.new('s',l); o.rotation_euler=rot; bpy.context.scene.collection.objects.link(o); return o
def world(col,s=1):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; b=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value=(*col,1); b.inputs[1].default_value=s
    return w
def shot(f):
    bpy.context.scene.render.filepath=os.path.abspath(f); bpy.ops.render.render(write_still=True)
