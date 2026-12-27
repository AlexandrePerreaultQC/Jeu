"""Fiches des propositions : pour chaque PNJ humain, trois modèles (nom, fiche).
1 : rustique (proportions réalistes), 2 : conte (trapu, grosses mains), 3 : nordique (élancé)."""


def v(name, build, **d):
    d['build'] = build
    return (name, d)


def trio(a, b, c):
    return [v(a[0], 'rustique', **a[1]), v(b[0], 'conte', **b[1]), v(c[0], 'nordique', **c[1])]


HOLD = {'r': 'hold'}
BOTH = {'l': 'hold', 'r': 'hold'}

LOT1 = [
    ('pauper', 'Le pauvre', trio(
        ('Le rapiécé', dict(cloth='7d6a52', cloth2='5a4a3a', pants='5c5046', boots='4a3a2c', belt='8a7350', skirt=0.3, stoop=1.0, hat='kerchief', hat_color='6f7460', hair='7a6a5a', beard='short', pose={'r': 'hold'}, props=[('staff', 'r', '', 0.35), ('pouch',)], panels=[('9a7a50', 0.3, 0.55, 0.06, 0.05), ('5f6a58', -0.3, 0.0, 0.05, 0.07)])),
        ('La grosse besace', dict(cloth='8a7d5c', pants='6a5a48', boots='5a4634', skirt=0.35, hat='felt', hat_color='59503f', hat_trim='8a6a3a', hair='8a7a66', beard='long', beard_color='b8ad9a', nose=1.7, pose={'r': 'hold'}, props=[('sack',), ('staff', 'r', '', 0.3)])),
        ('Le capuchon gris', dict(cloth='6a7072', cloth2='454b4e', pants='43474a', trim='8a8f88', skirt=0.55, hat='cowl', hat_color='50585a', cape='50585a', cape_len=0.75, tattered=True, hair='9a9a92', skin='c39a80', wraps='9a9484', stoop=0.8, pose={'r': 'chest', 'l': 'chest'}, props=[('mug', 'r', '8a8a80')])),
    )),
    ('musician', 'Le musicien', trio(
        ('Le luthiste', dict(cloth='8e3b34', sleeves='d9c9a0', pants='3a4a66', trim='e0b54a', skirt=0.3, hem=True, hat='beret', hat_color='2f5a52', hair='7a4a22', hair_style='long', pose={'l': 'chest', 'r': 'chest'}, props=[('lute',)])),
        ('Le joyeux tambour', dict(cloth='2f6b6a', sleeves='c9542f', pants='8a6a3a', trim='f0d27a', fat=1.35, hat='cap', hat_color='c9542f', hair='c9772f', beard='mustache', nose=1.5, pose={'l': 'hold', 'r': 'hold'}, props=[('drum',)])),
        ('La scalde à la flûte', dict(cloth='35486a', cloth2='222c44', pants='2a3040', trim='cfd8e0', skirt=0.75, hem=True, hair='e2d2a4', hair_style='braids', lips='a85a50', cape='1f4a5a', cape_len=0.82, fur='d8d2c4', pose={'l': 'chest', 'r': 'chest'}, props=[('flute',)])),
    )),
    ('patron', "L'habitué de la taverne", trio(
        ('Le pilier de comptoir', dict(cloth='73603f', sleeves='c9b894', pants='4a3f34', fat=1.45, hair='5a3a20', hair_style='bald', beard='short', nose=1.4, skin='e0a888', pose=HOLD, props=[('mug', 'r'), ('apron', '8a7350')])),
        ('Le marin en permission', dict(cloth='e3dccb', sleeves='35506e', pants='2c3a4e', belt='8a2f24', skirt=0.0, hat='kerchief', hat_color='a03428', hair='2a1c14', beard='long', nose=1.6, fat=1.2, pose=BOTH, props=[('mug', 'r'), ('mug', 'l', 'e8c870')])),
        ('La buveuse aux tresses', dict(cloth='7a4a5a', sleeves='d8ccb4', pants='4a3440', skirt=0.95, hair='b5502a', hair_style='braids', lips='a8564c', trim='d9a93e', hem=True, pose=HOLD, props=[('mug', 'r'), ('apron', 'e3d9c2'), ('pouch',)])),
    )),
    ('farmer', 'Le fermier', trio(
        ('Le faucheur', dict(cloth='b9a97e', sleeves='d8ceb0', pants='5a6a3a', boots='5a3a24', hat='straw', hat_color='d6b45e', hat_trim='8a4a2a', hair='6a4a28', beard='short', pose=HOLD, props=[('scythe',), ('pouch',)])),
        ('La fermière à la fourche', dict(cloth='5d7a4a', sleeves='e3d9c2', pants='6a5030', skirt=0.8, hair='c9883a', hair_style='braids', lips='a85a50', hat='kerchief', hat_color='b8432f', pose=HOLD, props=[('pitchfork',), ('apron',)])),
        ("L'éleveur des hautes terres", dict(cloth='4f5a48', sleeves='8a8270', pants='3a3a30', trim='b09a6a', skirt=0.45, fur='b9ac92', cape='6a5a3a', cape_len=0.45, hat='felt', hat_color='3f3a2e', hair='b09a70', beard='braided', wraps='b0a484', pose=HOLD, props=[('staff', 'r', '', 0.9), ('horn',)])),
    )),
    ('villager', "L'artisan", trio(
        ('Le forgeron', dict(cloth='55453a', forearm='c98a68', pants='35302c', fat=1.25, adjust={'w': 1.16}, hair='2a1c14', hair_style='bald', beard='long', gloves='3a2416', pose=HOLD, props=[('hammer',), ('apron', '6a4026')])),
        ('La boulangère', dict(cloth='b0654a', sleeves='f0e8d6', pants='6a4a3a', skirt=0.95, hair='8a5a2a', hair_style='bun', lips='a85a50', hat='cap', hat_color='f0e8d6', fat=1.25, pose={'l': 'hold'}, props=[('basket', 'l', 'd69a48'), ('apron', 'f4eee0')])),
        ('Le charpentier', dict(cloth='3f6a70', sleeves='cbbf9e', pants='4a3c2c', trim='d9c48a', skirt=0.25, hair='d8b46a', hair_style='long', beard='short', hat='kerchief', hat_color='2c4a50', pose=HOLD, props=[('axe', 'r'), ('bandolier',), ('apron', '8a6a42')])),
    )),
    ('burgher', 'Le bourgeois', trio(
        ('Le drapier', dict(cloth='4a3560', sleeves='6a5080', pants='2c2438', trim='d9a93e', skirt=0.65, hem=True, hat='felt', hat_color='2c2438', hat_trim='d9a93e', hair='6a5a4a', beard='mustache', pose={'r': 'chest'}, props=[('necklace',), ('pouch', LEATHER if False else '5a3a24', 1, True)])),
        ('Le bedonnant à fourrure', dict(cloth='8a2838', sleeves='8a2838', pants='e3d9c2', trim='e8c25a', fat=1.55, skirt=0.5, hem=True, fur='efe8da', cape='3a2a4a', cape_len=0.6, hat='beret', hat_color='3a2a4a', hair='b0a498', nose=1.5, skin='e2ac8c', props=[('necklace',), ('pouch',)])),
        ('La dame du quartier haut', dict(cloth='1f5a62', sleeves='2a747a', pants='1c3438', trim='cfd8e0', skirt=1.0, hem=True, hair='2a1c14', hair_style='bun', lips='9a3f44', cape='c8d4d8', cape_len=0.7, pose={'l': 'chest', 'r': 'chest'}, props=[('necklace', 'cfd8e0', '7a3fb0'), ('keys',)])),
    )),
    ('pedlar', 'Le colporteur', trio(
        ('La hotte pleine', dict(cloth='8a6a42', sleeves='c9b894', pants='4a4a3a', stoop=1.4, hat='felt', hat_color='6a3a2a', hair='5a4a3a', beard='short', pose=HOLD, props=[('backframe',), ('staff', 'r', '', 0.6)])),
        ('Le sac à merveilles', dict(cloth='2f6a5a', sleeves='d9a93e', pants='7a3a2a', trim='f0d27a', hem=True, skirt=0.45, fat=1.2, hat='point', hat_color='7a3a6a', hair='3a2a1a', beard='mustache', nose=1.8, pose={'l': 'hold'}, props=[('sack',), ('lantern', 'l'), ('necklace',)])),
        ('Le voyageur voilé', dict(cloth='7a5a44', cloth2='5a4030', pants='3a3028', skirt=0.7, hat='hood', hat_color='9a6a3a', scarf='b0432f', cape='6a4a30', cape_len=0.65, mask='b0432f', skin='b98060', wraps='c2b08a', props=[('backframe',), ('bandolier',), ('pouch', '6a4a2a', -1, True)])),
    )),
    ('merchant', 'Le riche marchand', trio(
        ("L'homme aux clés d'or", dict(cloth='24503c', sleeves='2f6a4e', pants='1f2a24', trim='e8c25a', skirt=0.8, hem=True, fur='6a4a34', hat='felt', hat_color='1f3a2c', hat_trim='e8c25a', hair='8a8078', beard='long', beard_color='a8a094', pose={'r': 'chest'}, props=[('keys',), ('necklace',), ('pouch', '5a3a24', 1, True)])),
        ('Le marchand à turban', dict(cloth='c2762a', sleeves='7a1f30', pants='3a2440', trim='f4d878', fat=1.6, skirt=0.7, hem=True, hat='cap', hat_color='7a1f30', hair='1c140e', beard='braided', nose=1.6, skin='a86c48', pose={'l': 'chest', 'r': 'chest'}, props=[('necklace', 'd9a93e', 'c01830'), ('pouch', '7a1f30', 1, True)])),
        ('La négociante du Nord', dict(cloth='22324e', sleeves='35486a', pants='1a2234', trim='e6c46a', skirt=0.95, hem=True, cape='7a2436', cape_len=0.92, fur='f0ebe0', hair='d8c498', hair_style='braids', lips='a04a48', pose={'l': 'hold'}, props=[('lantern', 'l'), ('necklace',), ('keys',)])),
    )),
    ('militia', 'Le milicien', trio(
        ('La garde de nuit', dict(cloth='6a5a3a', pants='3f3a30', armor='leather', armor_color='6a4228', hat='kettle', hat_color='6a727a', hair='4a2f1c', beard='short', pose={'r': 'hold', 'l': 'hold'}, props=[('spear',), ('lantern', 'l')])),
        ('Le marmiton enrôlé', dict(cloth='8a7a4a', sleeves='c9b894', pants='5a4634', armor='leather', armor_color='8a6a44', pauldrons=False, fat=1.3, hat='kettle', hat_color='7a6a5a', hair='c9772f', nose=1.5, pose={'r': 'hold', 'l': 'hold'}, props=[('pitchfork',), ('shield', 'l', 'round', '6a7a3a', IRON if False else '8a8f96')])),
        ("L'archère du guet", dict(cloth='3f5a4a', sleeves='6a7a5a', pants='2f3a30', armor='leather', armor_color='4a3424', skirt=0.35, hat='hood', hat_color='35503f', cape='35503f', cape_len=0.55, hair='b5602a', hair_style='long', lips='9a4a44', pose={'l': 'hold'}, props=[('bow',), ('quiver',)])),
    )),
]

LOT2 = [
    ('soldier', 'Le soldat', trio(
        ('La cotte et le nasal', dict(cloth='7a2a24', pants='35302c', armor='mail', hat='nasal', hat_color='7a828a', hair='4a2f1c', beard='short', panels=[('8e2f28', -0.2, 0.75, 0.1, 0.09)], pose={'r': 'hold', 'l': 'hold'}, props=[('spear',), ('shield', 'l', 'kite', '8e2f28')])),
        ('Le rempart', dict(cloth='2f4a6a', pants='3a3a40', armor='plate', armor_color='8a939c', greaves='8a939c', hat='kettle', hat_color='8a939c', hair='8a5a2a', beard='mustache', gloves='4a2c1a', pose={'r': 'hold', 'l': 'hold'}, props=[('halberd',), ('shield', 'l', 'tower', '2f4a6a', 'd9a93e', 'e8c25a')])),
        ('La lame du Nord', dict(cloth='24424e', pants='22282e', armor='mail', fur='8a7f6a', cape='1f3a48', cape_len=0.75, hat='bascinet', hat_color='9aa4ac', greaves='6a727a', gloves='2c2018', pose={'r': 'hold', 'l': 'hold'}, props=[('sword',), ('shield', 'l', 'round', '1f4a5a', 'cfd8e0', 'cfd8e0')])),
    )),
    ('castle_guard', 'Le garde du château', trio(
        ('Le grand heaume', dict(cloth='6a1018', pants='241c1c', armor='plate', armor_color='70767e', greaves='70767e', hat='greathelm', hat_color='70767e', hat_trim='d9a93e', gloves='3a3f46', panels=[('8e1420', -0.45, 0.8, 0.12, 0.1)], pose={'r': 'hold', 'l': 'hold'}, props=[('sword',), ('shield', 'l', 'kite', '8e1420', 'd9a93e', 'e8c25a')])),
        ('Le colosse rouge', dict(cloth='8e1420', pants='3a2a28', armor='plate', armor_color='9a8a5a', pauldron_size=1.45, greaves='9a8a5a', hat='greathelm', hat_color='9a8a5a', hat_trim='8e1420', gloves='6a5a30', pose={'r': 'hold'}, props=[('halberd',)])),
        ('Le veilleur ailé', dict(cloth='3a0f22', pants='1c1418', armor='plate', armor_color='4a505c', greaves='4a505c', hat='winged', hat_color='4a505c', hat_trim='cfd8e0', cape='6a0f20', cape_len=0.9, mask='3a404a', gloves='2a2e36', pose={'r': 'hold', 'l': 'hold'}, props=[('halberd',), ('shield', 'l', 'tower', '3a0f22', 'cfd8e0', 'cfd8e0')])),
    )),
    ('convoy_guard', 'Le garde du convoi', trio(
        ("L'escorte verte", dict(cloth='285640', pants='3a3428', armor='leather', armor_color='4a3420', hat='kettle', hat_color='6a727a', hair='5a3a20', beard='short', panels=[('285640', -0.25, 0.7, 0.09, 0.08)], pose={'r': 'hold'}, props=[('spear', 'r', '285640'), ('quiver',)])),
        ('Le porte-bouclier', dict(cloth='3f6a3a', sleeves='c9b894', pants='4a3a2a', armor='mail', hat='cap', hat_color='35552f', fat=1.25, hair='2a1c14', beard='long', nose=1.4, pose={'r': 'hold', 'l': 'hold'}, props=[('axe',), ('shield', 'l', 'round', '2f5a34', 'd9a93e', 'd9a93e')])),
        ("L'arbalétrière de route", dict(cloth='1f4a44', pants='2a2a26', armor='leather', armor_color='5a3a22', skirt=0.45, hat='felt', hat_color='1f3a30', hat_trim='cfd8e0', cape='2a4a3a', cape_len=0.6, scarf='b8862f', hair='8a3a1a', hair_style='braids', lips='9a4a44', pose={'l': 'hold'}, props=[('bow', 'l', '3a2a1a'), ('quiver',), ('pouch',)])),
    )),
    ('lord', 'Le seigneur du château', trio(
        ('Le roi de fer', dict(cloth='7a0c16', sleeves='5a0a12', pants='1c1416', trim='e8c25a', armor='plate', armor_color='3a3f48', ridge='e8c25a', greaves='3a3f48', skirt=0.35, hem=True, hat='crown', hat_color='d9a93e', hair='b8b2a8', hair_style='long', beard='long', frown=0.35, fur='f0ebe0', cape='56060e', cape_len=0.94, gloves='23262c', adjust={'h': 1.95, 'w': 1.15}, pose={'r': 'hold'}, props=[('greatsword',)])),
        ('Le tyran couronné', dict(cloth='8e1022', pants='2a1a1e', trim='f4d060', fat=1.6, skirt=0.75, hem=True, fur='f4f0e6', cape='4a0a3a', cape_len=0.95, cape_wide=1.3, hat='crown', hat_color='f0c040', gem='20a060', hair='2a1c14', beard='braided', nose=1.6, frown=0.5, adjust={'h': 1.75}, pose={'r': 'hold', 'l': 'chest'}, props=[('axe', 'r', True, 1.35), ('necklace',)])),
        ('Le seigneur aux bois', dict(cloth='14222e', sleeves='101a24', pants='0e1418', trim='9fe0e8', armor='plate', armor_color='232c38', ridge='7ad8e8', pauldron_size=1.35, spikes=True, greaves='232c38', skirt=0.55, hem=True, hat='antlers', hair='dfe8ee', hair_style='long', skin='b8b4bc', eyes='7af0ff', eye_glow=6.0, frown=0.4, cape='0c1a28', cape_len=0.97, tattered=True, fur='6a7884', gloves='141a22', adjust={'h': 2.05}, pose={'r': 'hold'}, props=[('greatsword', 'r', '9fe8ff', 0.8)])),
    )),
    ('bandit', 'Le bandit', trio(
        ('Le masqué', dict(cloth='4a3f34', pants='2c2a26', armor='leather', armor_color='3a2a1e', pauldrons=False, hat='hood', hat_color='3a3a30', mask='2a2622', frown=0.4, skirt=0.3, pose=BOTH, props=[('dagger', 'r'), ('dagger', 'l'), ('bandolier',)])),
        ('La brute borgne', dict(cloth='6a4a34', forearm='c98a68', pants='3a3024', fat=1.35, adjust={'w': 1.2}, hair='2a1c14', hair_style='mohawk', beard='short', patch=True, frown=0.55, nose=1.6, scarf='8a2a20', pose=HOLD, props=[('club',), ('pouch',)])),
        ("L'écumeuse des bois", dict(cloth='3f4a2c', sleeves='5a5a40', pants='2a2e1e', armor='leather', armor_color='4a3018', hair='9a3a18', hair_style='wild', lips='9a4a44', scarf='6a7a3a', cape='38421f', cape_len=0.6, tattered=True, wraps='7a6a4a', frown=0.3, pose={'r': 'hold', 'l': 'hold'}, props=[('sabre',), ('bow', 'l'), ('quiver',)])),
    )),
    ('bandit_chief', 'Le chef de bandits', trio(
        ('Le capitaine balafré', dict(cloth='5a1f1c', pants='1f1a18', armor='leather', armor_color='2a1c14', skirt=0.6, hat='felt', hat_color='1f1a18', hat_trim='b8432f', patch=True, hair='2a1c14', hair_style='long', beard='long', frown=0.5, cape='3a0f10', cape_len=0.7, pose=BOTH, props=[('sabre',), ('dagger', 'l'), ('bandolier', '1c1410', 'd9a93e'), ('keys',)])),
        ('Le gros ours', dict(cloth='4a3a2c', forearm='c08868', pants='2a241c', fat=1.55, adjust={'w': 1.3, 'h': 1.7}, armor='leather', armor_color='4a2a18', spikes=True, fur='6a5038', cape='3a2a1a', cape_len=0.55, hair='1c120c', hair_style='bald', beard='braided', frown=0.6, nose=1.7, pose=HOLD, props=[('axe', 'r', True, 1.25), ('pouch', '5a3a24', 1, True)])),
        ('La reine des chemins', dict(cloth='2a2036', sleeves='3a2c4a', pants='1a1422', armor='leather', armor_color='241824', trim='d9a93e', skirt=0.7, hem=True, hair='e8e0d0', hair_style='braids', lips='8a2a3a', frown=0.25, cape='4a1a4a', cape_len=0.88, tattered=True, fur='2a2a30', pose={'r': 'hold', 'l': 'hold'}, props=[('sword', 'r', 'cfd8e0', 0.7), ('dagger', 'l'), ('necklace', 'd9a93e', 'c01830')])),
    )),
    ('wrecker', 'Le naufrageur', trio(
        ('Le ramasseur d\'épaves', dict(cloth='3c5a62', sleeves='8a9a94', pants='2c3a3e', boots='2a2a22', skirt=0.3, hat='kerchief', hat_color='7a2a22', hair='4a3a2a', beard='short', wraps='9a9078', frown=0.3, pose=HOLD, props=[('sabre',), ('net',), ('pouch',)])),
        ('Le ciré et la lanterne', dict(cloth='b8862a', sleeves='b8862a', pants='3a4a52', boots='1f1c16', skirt=0.65, fat=1.3, hat='felt', hat_color='b8862a', hat_trim='7a5a1a', hair='8a8a82', beard='long', beard_color='c2c0b4', nose=1.6, pose=BOTH, props=[('lantern', 'l'), ('hook', 'r')])),
        ('La sirène des récifs', dict(cloth='1f4a52', sleeves='2a6a6e', pants='122a30', trim='9fd8c8', skirt=0.6, tattered=True, hair='2a8a7a', hair_style='wild', skin='b8c0b4', eyes='0c3a34', lips='3a6a66', cape='163a44', cape_len=0.7, frown=0.25, pose={'r': 'hold'}, props=[('spear',), ('net',), ('necklace', 'e8efee', '4fc3b0')])),
    )),
    ('wreck_master', 'Le maître naufrageur', trio(
        ('Le vieux capitaine', dict(cloth='1c2c48', sleeves='1c2c48', pants='14181f', trim='d9a93e', skirt=0.75, hem=True, hat='felt', hat_color='14202f', hat_trim='d9a93e', hair='d8d4cc', hair_style='long', beard='long', patch=True, frown=0.4, pose=BOTH, props=[('sabre',), ('hook', 'l'), ('bandolier',)])),
        ("L'ancre vivante", dict(cloth='2f4a4a', forearm='b88a70', pants='1f2a2a', fat=1.6, adjust={'w': 1.3, 'h': 1.75}, armor='mail', hat='horned', hat_color='4a5a54', hair_style='bald', beard='braided', beard_color='3a5a4a', nose=1.7, frown=0.55, pose={'r': 'hold', 'l': 'hold'}, props=[('greatsword', 'r', '6a7a74'), ('net',), ('keys',)])),
        ('Le spectre du phare', dict(cloth='16262c', sleeves='16262c', pants='0c1418', trim='7ad8c8', skirt=0.95, tattered=True, hat='cowl', hat_color='14242a', cape='10222a', cape_len=0.95, skin='9ab0aa', eyes='8affe0', eye_glow=6.0, frown=0.45, beard='long', beard_color='7a9a94', adjust={'h': 2.02}, pose={'r': 'hold', 'l': 'hold'}, props=[('staff', 'r', '6af0d0', 0.95), ('lantern', 'l')])),
    )),
]

_GOB = dict(skin='7fa05a', ears=1.0, eyes='e8b020', eye_white='2a1c10', nose=1.7, hair_style='bald', lips='4a5a30', frown=0.45, boots='4a3424')
_SMALL = {'h': 1.22, 'hd': 1.6, 'hand': 1.6, 'leg': 0.4}


def gob(a, b, c):
    out = []
    for (name, d), skin, adj in ((a, '7fa05a', {}), (b, '8aa84a', {'w': 1.3, 'h': 1.12, 'hd': 1.8, 'hand': 1.9}), (c, '7a98a0', {'h': 1.34, 'hd': 1.42, 'w': 0.85, 'leg': 0.47})):
        e = dict(_GOB, skin=skin, adjust={**_SMALL, **adj, **d.pop('grow', {})})
        e.update(d)
        e['build'] = 'rustique'
        out.append((name, e))
    return out


LOT2 += [
    ('goblin', 'Le gobelin', gob(
        ('Le chapardeur', dict(cloth='6a5030', pants='4a3820', skirt=0.3, tusks=True, pose=HOLD, props=[('dagger',), ('sack', 'back', '7a6a48')])),
        ('Le tonneau à dents', dict(cloth='7a4a2a', pants='3a2a18', skirt=0.25, tusks=True, hat='kettle', hat_color='6a5a4a', pose=HOLD, props=[('club',)])),
        ('Le gobelin des glaces', dict(cloth='3a4a5a', pants='26303c', skirt=0.45, hat='hood', hat_color='35465a', fur='d8d4c8', eyes='9ae8ff', pose=HOLD, props=[('spear',)])),
    )),
    ('goblin_archer', 'Le gobelin archer', gob(
        ('Le braconnier', dict(cloth='4a5a2c', pants='3a3420', skirt=0.35, hat='hood', hat_color='44522a', pose={'l': 'hold'}, props=[('bow',), ('quiver',)])),
        ("L'œil unique", dict(cloth='8a3a24', pants='3a2a18', patch=True, hat='cap', hat_color='5a3a20', tusks=True, pose={'l': 'hold'}, props=[('bow', 'l', '3a2414'), ('quiver',), ('bandolier',)])),
        ('La traqueuse peinte', dict(cloth='2c3c4a', pants='1f2a34', hair='e8efee', hair_style='mohawk', scarf='b8432f', wraps='8a9aa0', cape='26384a', cape_len=0.5, pose={'l': 'hold'}, props=[('bow', 'l', 'cfc3a8'), ('quiver',)])),
    )),
    ('goblin_chief', 'Le chef gobelin', gob(
        ('Le roi de la ferraille', dict(cloth='6a2a1c', pants='2c2014', armor='plate', armor_color='7a6248', spikes=True, hat='crown', hat_color='9a8a6a', tusks=True, cape='5a1f14', cape_len=0.8, pose=HOLD, grow={'h': 1.45}, props=[('axe', 'r', True, 1.1)])),
        ('Le gros mangeur', dict(cloth='8a6a2a', pants='3a2a18', fat=1.7, skirt=0.4, tusks=True, hat='horned', hat_color='5a5a5a', fur='7a5a3a', pose=BOTH, grow={'h': 1.4, 'w': 1.45}, props=[('club',), ('mug', 'l', '9ac040'), ('necklace', 'e3d9c2', 'b8432f'), ('keys',)])),
        ('La chamane', dict(cloth='2a2a4a', pants='1c1c30', skirt=0.9, tattered=True, hat='antlers', hair='e8efee', hair_style='long', eyes='c07aff', eye_glow=4.0, fur='4a4a5a', pose=HOLD, grow={'h': 1.5}, props=[('staff', 'r', 'b060ff', 0.7), ('necklace', 'e3d9c2', '9a50e0')])),
    )),
]
