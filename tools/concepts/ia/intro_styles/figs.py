from fig import *
def tint(objs,rules):
    """couleurs : premier morceau de nom de matiere -> couleur (le tissu du jeu est gris, a teindre)."""
    for o in objs.values():
        for sl in o.material_slots:
            m=sl.material
            for k,c in rules:
                if m.name.split('.')[0].startswith(k):
                    nt=m.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]; i=b.inputs['Base Color']
                    mx=[n for n in nt.nodes if n.type=='MIX']
                    if mx:
                        for s in mx[0].inputs:
                            if s.type=='RGBA' and not s.is_linked: s.default_value=(*c,1)
                    elif i.is_linked:
                        src=i.links[0].from_socket; x=nt.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1
                        nt.links.new(src,x.inputs[6]); x.inputs[7].default_value=(*c,1); nt.links.new(x.outputs[2],i)
                    break
def person(body,head,armor,hide=(),rules=()):
    o=load(body)
    h=load(head) if head else {}
    for k in ('tete','cheveux','barbe'):
        if k in h:
            if k in o: bpy.data.objects.remove(o.pop(k))
            o[k]=h.pop(k)
    for r in h.values(): bpy.data.objects.remove(r)
    if armor:
        a=load(armor)
        for k,v in a.items(): o['torse_a' if k=='torse' else k]=v
    for k in hide:
        if k in o: bpy.data.objects.remove(o.pop(k))
    tint(o,rules); return o
