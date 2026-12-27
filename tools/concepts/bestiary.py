"""Fiches des boss et des bêtes, puis rendu.
python bestiary.py <dossier> [--only=wolf,troll] [--samples=20]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forge, beasts
from mathutils import Vector


def q(base, *three):
    return [(name, 'quad', {**base, **over}) for name, over in three]


def t(form, *three):
    return [(name, form, d) for name, d in three]


BOSSES = [
    ('troll', 'Le troll des cavernes', t('troll',
        ('Le moussu', dict(skin='6f8a5a', belly='92a878', moss='47602a', weapon='club')),
        ('Le troll de cristal', dict(skin='56687a', belly='7a8c9c', crystals='7ae8ff', eyes='8af0ff', hide='2a3440')),
        ('Le chef aux crânes', dict(skin='a07a56', belly='c09a72', skulls=True, mohawk='b8432f', hide='3a2418', weapon='axe'))),
    ),
    ('sorcerer', 'Le sorcier des pierres', t('mage',
        ('Le patriarche', dict(robe='3a2a6a', trim='e8c25a', hat='point', eyes='b08aff', glow='9a6aff')),
        ('La runiste', dict(robe='1f5058', trim='9fe8e0', cape='14343a', eyes='6af0ff', glow='50e0ff', beard=None, hair_style='braids', hat='antlers', wear={'lips': '7a4a58'})),
        ('Le liche de granit', dict(robe='2a2a2e', trim='ff8a3a', cape='1c1a1e', skin='8a8a84', eyes='ff8a30', glow='ff6a10', hat='cowl', beard_color='6a6a66'))),
    ),
    ('cursed_knight', 'Le chevalier maudit', t('knight',
        ('Le cornu violet', dict(under='241630', metal='464a5a', trim='b060ff', glove='2a2a36', helm='horned', eyes='c070ff', cape='2a0f3a', props=[('greatsword', 'r', 'b888ff', 1.2)])),
        ("Le gisant de rouille", dict(under='2c2018', metal='6a4a34', trim='8a9a6a', glove='3a2c1c', helm='greathelm', eyes='8aff60', cape='2a3018', spikes=False, pauldron=2.0, props=[('axe', 'r', True, 1.7), ('shield', 'l', 'tower', '3a2c1c', '6a4a34', '8a9a6a')])),
        ('Le paladin de givre', dict(under='14283a', metal='9ab4c8', trim='e8f8ff', glove='5a7a8a', helm='winged', eyes='7ae8ff', cape='1a3a5a', crystals='9ae8ff', props=[('greatsword', 'r', 'bfefff', 1.5)], wear={'mask': '1c2c3a'}))),
    ),
    ('magma_golem', 'Le golem de magma', t('golem',
        ('Le basalte', dict(rock='3a3230', core='ff5a08')),
        ('La météorite cornue', dict(rock='221c26', core='ff2a50', horns='55485a', spikes='ff5070', wide=1.1, fist=1.25, shoulder=1.15, head=0.9)),
        ('Le volcan endormi', dict(rock='6a5a4c', core='ffa018', moss='4a5a2a', wide=1.2, shoulder=1.35, head=0.75, eyes='ffb020'))),
    ),
    ('mist_dragon', 'Le Dragon de brume', t('dragon',
        ('La wyverne de givre', dict(coat='8ab0c4', belly='dbe8ee', wing='4a7a96', horn='eef6fa', eyes='7af0ff', crystals='aef0ff', horns=2)),
        ('Le grand ver des brumes', dict(coat='3a5a52', belly='9ab4a0', wing='243c3a', horn='d8d0b0', eyes='c8ff70', mane='cfe0dc', horns=3, torn=True, span=2.4)),
        ("Le dragon d'aurore", dict(coat='1c1c3a', belly='4a3a6a', wing='1f8a80', horn='cfc8e8', eyes='70ffd0', spine=0.36, spine_glow=3.0, horns=3, span=2.9))),
    ),
]

WOLF = dict(len=1.05, height=0.82, girth=0.2, neck=0.3, head=0.15, snout=0.18, snout_r=0.06, ear=0.14, ear_w=0.06, neck_fwd=0.75, neck_up=0.55, claws=True, tail=('bush', 0.55))
BOAR = dict(len=1.05, height=0.72, girth=0.29, neck=0.12, neck_fwd=0.95, neck_up=0.0, neck_r=0.75, head=0.2, snout=0.2, snout_r=0.085, snout_drop=0.1, ear=0.12, ear_w=0.055, hoof=True, hump=0.07, slope=0.06, leg_r=0.27, tail=('rope', 0.22))
DEER = dict(len=1.1, height=1.15, girth=0.2, neck=0.55, neck_fwd=0.45, neck_up=0.9, neck_r=0.5, head=0.13, snout=0.14, snout_r=0.055, ear=0.15, ear_w=0.055, ear_out=0.8, hoof=True, leg_r=0.27, tail=('puff', 0.09, 'e8e0d0'))
BEAR = dict(len=1.25, height=1.05, girth=0.42, neck=0.18, neck_fwd=0.95, neck_up=0.35, neck_r=0.68, head=0.25, snout=0.16, snout_r=0.105, ear=0.09, ear_w=0.08, ear_tip=0.6, claws=True, leg_r=0.38, hump=0.1, tail=('puff', 0.1))
FOX = dict(len=0.62, height=0.44, girth=0.115, neck=0.14, head=0.1, snout=0.11, snout_r=0.035, ear=0.14, ear_w=0.052, leg_r=0.3, tail=('bush', 0.55))
RABBIT = dict(len=0.34, height=0.27, girth=0.12, neck=0.07, neck_up=1.0, neck_fwd=0.6, head=0.095, snout=0.02, snout_r=0.035, ear=0.22, ear_w=0.042, ear_out=0.25, ear_back=0.35, leg_r=0.36, tail=('puff', 0.07, 'f4f0ea'), rump=1.25)
PONY = dict(len=0.95, height=1.0, girth=0.27, neck=0.36, neck_fwd=0.5, neck_up=0.85, neck_r=0.58, head=0.17, snout=0.2, snout_r=0.085, snout_drop=0.2, ear=0.12, ear_w=0.045, hoof=True, leg_r=0.29)
HORSE = dict(len=1.25, height=1.4, girth=0.29, neck=0.6, neck_fwd=0.55, neck_up=0.85, neck_r=0.52, head=0.17, snout=0.28, snout_r=0.08, snout_drop=0.3, ear=0.14, ear_w=0.045, hoof=True, leg_r=0.27)
COURSER = dict(HORSE, height=1.5, girth=0.27, len=1.3, neck=0.66, leg_r=0.25)
WAR = dict(HORSE, height=1.55, girth=0.36, len=1.35, neck=0.6, neck_r=0.62, leg_r=0.32)

BEASTS = [
    ('rabbit', 'Le lapin', q(RABBIT, ('Le garenne', dict(coat='8a6e52', belly='d8c8ae', sock='a88a6a')), ('Le lièvre des neiges', dict(coat='e8ecee', ear_c='d0d8dc', ear=0.3, len=0.4, height=0.34, eyes='8a2a20')),
                             ('Le jackalope', dict(coat='b89a6a', belly='e8dcc0', antlers=('tine', 0.22, 'e3d9c2'), girth=0.13)))),
    ('fox', 'Le renard', q(FOX, ('Le roux', dict(coat='c4642a', belly='f0e6d8', sock='2a1c14', muzzle='e8ddd0', tail_tip='f4f0ea')), ('Le renard polaire', dict(coat='e4e8ea', sock='c2ccd2', ear=0.09, ear_w=0.06, snout=0.08, girth=0.13, eyes='2a6a90', tail=('bush', 0.62))),
                           ('Le renard de brume', dict(coat='4a5a6a', belly='b8c8d0', sock='1c242c', eyes='8af0ff', eye_glow=3.0, ear=0.19, tail_tip='9fe8e0', ruff='8a9aaa')))),
    ('deer', 'Le cerf', q(DEER, ('Le dix-cors', dict(coat='9a6a42', belly='d8c4a4', sock='5a3c28', antlers=('tine', 0.55, 'c8b48c'))), ("L'orignal", dict(coat='4a3424', sock='9a8a72', girth=0.29, head=0.17, snout=0.24, snout_r=0.1, snout_drop=0.2, neck=0.4, height=1.3, antlers=('palm', 0.6, 'd8c49c'))),
                          ('Le cerf blanc aux bois de givre', dict(coat='dfe6e8', sock='aebcc4', eyes='50d0ff', eye_glow=3.0, antlers=('tine', 0.7, '9fe8ff'), ruff='f4f8fa')))),
    ('boar', 'Le sanglier', q(BOAR, ('Le solitaire', dict(coat='4a3628', tusks=0.14, ridge=('1c140e', 0.12))), ('Le laineux', dict(coat='8a5a32', girth=0.34, tusks=0.26, ruff='6a4426', mane=('3a2414', 0.16))),
                             ('Le dos de fer', dict(coat='2c2a2e', tusks=0.2, ridge=('8a929a', 0.2), eyes='ff5030', eye_glow=3.0, hump=0.14, spots='4a484e')))),
    ('wolf', 'Le loup', q(WOLF, ('Le gris', dict(coat='777c82', belly='c8ccd0', sock='5a5e64', muzzle='b0b4b8', eyes='d8a020', fangs=0.04)), ('Le loup-garou des bois', dict(coat='2a221e', girth=0.25, chest=1.3, height=0.95, eyes='ff3020', eye_glow=4.0, mane=('140e0c', 0.2), fangs=0.09, ridge=('140e0c', 0.1))),
                          ('Le loup blanc des neiges', dict(coat='e2e8ec', sock='b8c4cc', eyes='40c0ff', eye_glow=2.0, ruff='f4f8fa', height=0.92, fangs=0.05, tail=('bush', 0.68))))),
    ('bear', "L'ours", q(BEAR, ("Le brun", dict(coat='6a4226', muzzle='a07a54', sock='4a2c18')), ('Le grand ours polaire', dict(coat='e8e6dc', muzzle='c8c4b8', height=1.2, neck=0.3, len=1.35, head=0.22, snout=0.2, fangs=0.07)),
                         ("L'ours balafré aux cristaux", dict(coat='2a2830', muzzle='5a5660', eyes='8af0ff', eye_glow=4.0, crystals='7ad8ff', hump=0.16, fangs=0.09, ruff='44404c')))),
    ('bat', 'La chauve-souris géante', t('bat', ('La brune', dict(coat='4a3428', wing='7a4a42', eyes='ffb020')), ("L'oreillarde pâle", dict(coat='b8aca0', wing='c88a80', eyes='d02020', ear=0.26, head=0.9, ruff='e0d8cc', span=1.0)),
                                       ('La vampire des cristaux', dict(coat='1c1830', wing='3a2a5a', eyes='8af0ff', span=1.3, crystals='b080ff')))),
    ('spider', "L'araignée des cavernes", t('spider', ('La tisseuse rayée', dict(coat='3a2c22', leg='5a4432', joint='c8a060', eyes='ff3020', mark='c8a060')), ('La mygale', dict(coat='2a1c1a', leg='3a2420', eyes='ff9020', hairs='7a4a30', tip='e07030', tall=0.75)),
                                           ('La cristalline', dict(coat='24344a', leg='3a5a78', eyes='8af0ff', crystals='8ae8ff', tip='bfefff', tall=1.15)))),
    ('brood_spider', "L'araignée mère", t('spider', ('La pondeuse', dict(size=1.6, coat='5a2a48', leg='4a2240', eyes='ff8020', eggs='e8d8a0', tip='e8b020')), ('La veuve', dict(size=1.6, coat='141216', leg='1c1a20', eyes='ff2020', mark='e01830', mark_glow=2.0, tall=1.35)),
                                         ('La reine cuirassée', dict(size=1.65, coat='2a3a2c', leg='34442f', eyes='c0ff40', plates='6a7a4a', hairs='1c281c', tip='c8d080')))),
    ('pony', 'Le poney', q(PONY, ('Le bai à la frange', dict(coat='8a5630', sock='3a2414', mane=('2a1a10', 0.16), tail=('hair', 0.55, '2a1a10'), saddle='7a3a22')), ("Le fjord", dict(coat='d8c090', muzzle='f0e4c8', mane=('2c2418', 0.13), tail=('hair', 0.55, 'e8dcb8'), girth=0.3, saddle='2f4a5a', bags='8a6a42')),
                           ('Le hirsute des îles', dict(coat='4a4440', sock='c8c4bc', mane=('e0ddd4', 0.24), tail=('hair', 0.6, 'e0ddd4'), ruff='5a544e', saddle='5a2a1c')))),
    ('horse', 'Le cheval', q(HORSE, ('Le bai', dict(coat='6a3418', sock='1c100a', mane=('140c08', 0.2), tail=('hair', 0.85, '140c08'), saddle='4a2414')), ('Le pommelé', dict(coat='b8bcc0', sock='6a6e74', spots='e8ecee', mane=('5a5e66', 0.24), tail=('hair', 0.9, '5a5e66'), saddle='2a3a5a', bags='6a4a2a')),
                            ('Le palomino', dict(coat='c89848', sock='f0e8d8', mane=('f4ecd4', 0.28), tail=('hair', 0.95, 'f4ecd4'), saddle='7a1f28')))),
    ('courser', 'Le coursier', q(COURSER, ('La flèche noire', dict(coat='18141a', mane=('0c0a0e', 0.26), tail=('hair', 0.95, '0c0a0e'), saddle='8e1420')), ('Le blanc des hérauts', dict(coat='eef0f0', muzzle='c8b8b0', mane=('d8d8d4', 0.3), tail=('hair', 1.0, 'd8d8d4'), saddle='1f4a7a', barding=None)),
                               ('Le coursier de brume', dict(coat='3a5266', sock='9fe8e0', mane=('bff4ee', 0.3), tail=('hair', 1.0, 'bff4ee'), eyes='8af0ff', eye_glow=4.0, saddle='14222e')))),
    ('warhorse', 'Le destrier en armure', q(WAR, ('Le caparaçon bleu', dict(coat='241a16', mane=('100c0a', 0.18), tail=('hair', 0.85, '100c0a'), barding=('22386a', 'cfd8e0'), saddle='3a2414')), ('Le destrier rouge et or', dict(coat='8a5a34', mane=('2a180c', 0.18), tail=('hair', 0.85, '2a180c'), barding=('8e1420', 'e8b83a'), saddle='2a1810')),
                                   ('La licorne de guerre', dict(coat='d8dce0', mane=('e8f4f8', 0.3), tail=('hair', 0.95, 'e8f4f8'), barding=('1c2430', '9fe8e0'), antlers=('unicorn', 0.0, 'e8d8a0'), saddle='101820')))),
]

# la licorne n'a qu'une corne : on retire les bois et on la pose à part
for _k, _n, variants in BEASTS:
    for _name, _form, d in variants:
        if d.get('antlers') and d['antlers'][0] == 'unicorn':
            d['antlers'] = None
            d['horn'] = 'e8d8a0'


def horn(d):
    """Corne unique, au front."""
    L, H, G = d['len'], d['height'], d['girth']
    base = Vector((0, -L * 0.34, H - G * 0.7 + G * 0.55)) + Vector((0, -G * 0.5, G * 0.4))
    head = base + Vector((0, -d['neck'] * d['neck_fwd'], d['neck'] * d['neck_up']))
    a = head + Vector((0, -d['head'] * 0.6, d['head'] * 0.6))
    forge.cone(a, a + Vector((0, -0.28, 0.4)), 0.045, forge.mat(d['horn'], 0.3, glow=0.4), 8)


# Retouche de la proposition choisie (hors de la numérotation des planches).
TROLL_RETOUCHE = dict(BOSSES[0][2][0][2], retouche=True, weapon=None, shade='566c44')


def portrait(form, d, path, samples=20, turn=None, size=(420, 600)):
    import bpy
    forge.reset()
    forge.studio()

    def make():
        beasts.FORMS[form](d)
        if d.get('horn') and form == 'quad':
            horn(d)
    objs = forge.made(make)
    if turn is None:
        base = 0.75 if form == 'quad' else 0.0 if form in ('bat', 'golem') else 0.55 if form == 'dragon' else 0.3
        turn = -base if form == 'quad' else base * 0.8
    forge.move(objs, (0, 0, 0), turn)
    # cadrage d'après l'encombrement
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector([min(p[k] for p in pts) for k in range(3)])
    hi = Vector([max(p[k] for p in pts) for k in range(3)])
    mid = (lo + hi) / 2
    span = max(hi.z - lo.z, (hi.x - lo.x) * 1.45 * size[1] / size[0] * 0.7)
    dist = span * 100 / 36 * 1.12
    forge.render(path, (mid.x, lo.y - dist, mid.z + span * 0.22), mid, size, 100, samples)


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1])
    opts = dict(a[2:].split('=') for a in sys.argv[2:])
    only = opts.get('only', '').split(',') if opts.get('only') else None
    for kind, _, variants in BOSSES + BEASTS:
        if only and kind not in only:
            continue
        for i, (_, form, d) in enumerate(variants):
            portrait(form, d, f'{out}/{kind}_{i + 1}.png', int(opts.get('samples', 20)))
        print('FAIT', kind, flush=True)
